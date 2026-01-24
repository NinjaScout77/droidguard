"""Device management API endpoints."""

from typing import List
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..core.database import get_db
from ..models.models import Device, User
from ..schemas.schemas import DeviceCreate, DeviceResponse, DeviceUpdate
from .dependencies import get_current_active_user

router = APIRouter()


@router.post("/", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
async def create_device(
    device_data: DeviceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Device:
    """Register a new Android device.

    Args:
        device_data: Device registration data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Created device object.

    Raises:
        HTTPException: If device with serial already exists.
    """
    # Check if device exists
    result = await db.execute(
        select(Device).where(Device.serial == device_data.serial)
    )
    existing_device = result.scalar_one_or_none()

    if existing_device:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Device with serial {device_data.serial} already registered"
        )

    # Create device
    device = Device(
        serial=device_data.serial,
        model=device_data.model,
        android_version=device_data.android_version,
        sdk_version=device_data.sdk_version,
        is_rooted=device_data.is_rooted,
        is_emulator=device_data.is_emulator,
        status="connected",
        last_seen=datetime.utcnow()
    )

    db.add(device)
    await db.commit()
    await db.refresh(device)

    return device


@router.get("/", response_model=List[DeviceResponse])
async def list_devices(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> List[Device]:
    """List all registered devices.

    Args:
        skip: Number of records to skip (pagination).
        limit: Maximum number of records to return.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        List of devices.
    """
    result = await db.execute(
        select(Device).offset(skip).limit(limit)
    )
    devices = result.scalars().all()
    return devices


@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device(
    device_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Device:
    """Get device by ID.

    Args:
        device_id: Device UUID.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Device object.

    Raises:
        HTTPException: If device not found.
    """
    result = await db.execute(
        select(Device).where(Device.id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    return device


@router.patch("/{device_id}", response_model=DeviceResponse)
async def update_device(
    device_id: UUID,
    device_update: DeviceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Device:
    """Update device information.

    Args:
        device_id: Device UUID.
        device_update: Device update data.
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Updated device object.

    Raises:
        HTTPException: If device not found.
    """
    result = await db.execute(
        select(Device).where(Device.id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    # Update fields
    update_data = device_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(device, field, value)

    device.last_seen = datetime.utcnow()

    await db.commit()
    await db.refresh(device)

    return device


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_device(
    device_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> None:
    """Delete a device.

    Args:
        device_id: Device UUID.
        db: Database session.
        current_user: Current authenticated user.

    Raises:
        HTTPException: If device not found.
    """
    result = await db.execute(
        select(Device).where(Device.id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found"
        )

    await db.delete(device)
    await db.commit()
