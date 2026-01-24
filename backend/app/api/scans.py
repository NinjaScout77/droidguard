"""Scan management API endpoints."""

from typing import List
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..core.database import get_db
from ..models.models import Scan, APK, Device, User, Finding
from ..schemas.schemas import (
    ScanCreate,
    ScanResponse,
    ScanUpdate,
    FindingResponse
)
from .dependencies import get_current_active_user

router = APIRouter()


@router.post("/", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
async def create_scan(
    scan_data: ScanCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Scan:
    """Create a new scan.

    Args:
        scan_data: Scan configuration data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created scan object.

    Raises:
        HTTPException: If APK or device not found.
    """
    # Verify APK exists
    apk_result = await db.execute(
        select(APK).where(APK.id == scan_data.apk_id)
    )
    apk = apk_result.scalar_one_or_none()

    if not apk:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="APK not found"
        )

    # Verify device exists
    device_result = await db.execute(
        select(Device).where(Device.id == scan_data.device_id)
    )
    device = device_result.scalar_one_or_none()

    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    # Create scan
    scan = Scan(
        apk_id=scan_data.apk_id,
        device_id=scan_data.device_id,
        started_by=current_user.id,
        team_id=current_user.team_id,
        autonomy_level=scan_data.autonomy_level,
        build_type=scan_data.build_type,
        categories=scan_data.categories,
        config=scan_data.config,
        started_at=datetime.utcnow()
    )

    db.add(scan)
    await db.commit()
    await db.refresh(scan)

    # TODO: Trigger scan execution (Phase 8 - Orchestration)
    # await mission_control.start_scan(scan.id)

    return scan


@router.get("/", response_model=List[ScanResponse])
async def list_scans(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> List[Scan]:
    """List all scans.

    Args:
        skip: Number of records to skip (pagination).
        limit: Maximum number of records to return.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        List of scans.
    """
    # Filter by team if user has team
    query = select(Scan).offset(skip).limit(limit).order_by(Scan.started_at.desc())

    if current_user.team_id:
        query = query.where(Scan.team_id == current_user.team_id)

    result = await db.execute(query)
    scans = result.scalars().all()
    return scans


@router.get("/{scan_id}", response_model=ScanResponse)
async def get_scan(
    scan_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Scan:
    """Get scan by ID.

    Args:
        scan_id: Scan UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Scan object.

    Raises:
        HTTPException: If scan not found or access denied.
    """
    result = await db.execute(
        select(Scan).where(Scan.id == scan_id)
    )
    scan = result.scalar_one_or_none()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )

    # Check team access
    if current_user.team_id and scan.team_id != current_user.team_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    return scan


@router.patch("/{scan_id}", response_model=ScanResponse)
async def update_scan(
    scan_id: UUID,
    scan_update: ScanUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Scan:
    """Update scan status/progress.

    Args:
        scan_id: Scan UUID.
        scan_update: Scan update data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated scan object.

    Raises:
        HTTPException: If scan not found or access denied.
    """
    result = await db.execute(
        select(Scan).where(Scan.id == scan_id)
    )
    scan = result.scalar_one_or_none()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )

    # Check team access
    if current_user.team_id and scan.team_id != current_user.team_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    # Update fields
    update_data = scan_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(scan, field, value)

    await db.commit()
    await db.refresh(scan)

    return scan


@router.get("/{scan_id}/findings", response_model=List[FindingResponse])
async def get_scan_findings(
    scan_id: UUID,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> List[Finding]:
    """Get all findings for a scan.

    Args:
        scan_id: Scan UUID.
        skip: Number of records to skip (pagination).
        limit: Maximum number of records to return.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        List of findings.

    Raises:
        HTTPException: If scan not found or access denied.
    """
    # Verify scan exists and user has access
    scan_result = await db.execute(
        select(Scan).where(Scan.id == scan_id)
    )
    scan = scan_result.scalar_one_or_none()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )

    if current_user.team_id and scan.team_id != current_user.team_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )

    # Get findings
    result = await db.execute(
        select(Finding)
        .where(Finding.scan_id == scan_id)
        .offset(skip)
        .limit(limit)
        .order_by(Finding.severity.desc(), Finding.created_at.desc())
    )
    findings = result.scalars().all()
    return findings
