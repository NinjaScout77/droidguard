"""APK management API endpoints."""

import hashlib
import os
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..core.database import get_db
from ..core.config import settings
from ..models.models import APK, User
from ..schemas.schemas import APKCreate, APKResponse
from .dependencies import get_current_active_user

router = APIRouter()


def calculate_sha256(file_path: str) -> str:
    """Calculate SHA256 hash of a file.

    Args:
        file_path: Path to file.

    Returns:
        SHA256 hash as hex string.
    """
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


@router.post("/upload", response_model=APKResponse, status_code=status.HTTP_201_CREATED)
async def upload_apk(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> APK:
    """Upload an APK file.

    Args:
        file: APK file upload.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created APK object.

    Raises:
        HTTPException: If file is not APK or too large.
    """
    # Validate file type
    if not file.filename.endswith('.apk'):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an APK"
        )

    # Create storage directory
    os.makedirs(settings.APK_STORAGE_PATH, exist_ok=True)

    # Save file temporarily to calculate hash
    temp_path = os.path.join(settings.APK_STORAGE_PATH, f"temp_{file.filename}")

    try:
        # Save file
        with open(temp_path, "wb") as buffer:
            content = await file.read()

            # Check file size
            if len(content) > settings.MAX_UPLOAD_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE} bytes"
                )

            buffer.write(content)

        # Calculate SHA256
        sha256 = calculate_sha256(temp_path)

        # Check if APK already exists
        result = await db.execute(
            select(APK).where(APK.sha256 == sha256)
        )
        existing_apk = result.scalar_one_or_none()

        if existing_apk:
            os.remove(temp_path)  # Clean up temp file
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="APK already exists",
                headers={"X-Existing-APK-ID": str(existing_apk.id)}
            )

        # Rename to SHA256
        final_path = os.path.join(settings.APK_STORAGE_PATH, f"{sha256}.apk")
        os.rename(temp_path, final_path)

        # Create APK record (basic info - will be enriched by recon agent)
        apk = APK(
            package_name=file.filename.replace('.apk', ''),  # Placeholder
            file_path=final_path,
            sha256=sha256,
            file_size=len(content),
            uploaded_by=current_user.id
        )

        db.add(apk)
        await db.commit()
        await db.refresh(apk)

        return apk

    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        # Clean up on error
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload APK: {str(e)}"
        )


@router.get("/", response_model=List[APKResponse])
async def list_apks(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> List[APK]:
    """List all uploaded APKs.

    Args:
        skip: Number of records to skip (pagination).
        limit: Maximum number of records to return.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        List of APKs.
    """
    result = await db.execute(
        select(APK).offset(skip).limit(limit).order_by(APK.uploaded_at.desc())
    )
    apks = result.scalars().all()
    return apks


@router.get("/{apk_id}", response_model=APKResponse)
async def get_apk(
    apk_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> APK:
    """Get APK by ID.

    Args:
        apk_id: APK UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        APK object.

    Raises:
        HTTPException: If APK not found.
    """
    result = await db.execute(
        select(APK).where(APK.id == apk_id)
    )
    apk = result.scalar_one_or_none()

    if not apk:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="APK not found"
        )

    return apk


@router.delete("/{apk_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_apk(
    apk_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> None:
    """Delete an APK.

    Args:
        apk_id: APK UUID.
        db: Database session.
        current_user: Current authenticated user.

    Raises:
        HTTPException: If APK not found.
    """
    result = await db.execute(
        select(APK).where(APK.id == apk_id)
    )
    apk = result.scalar_one_or_none()

    if not apk:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="APK not found"
        )

    # Delete file
    if os.path.exists(apk.file_path):
        os.remove(apk.file_path)

    await db.delete(apk)
    await db.commit()
