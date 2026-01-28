"""Device management API endpoints."""

import asyncio
import logging
from typing import List
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..core.database import get_db
from ..core.config import settings
from ..models.models import Device, User
from ..schemas.schemas import DeviceCreate, DeviceResponse, DeviceUpdate
from .dependencies import get_current_active_user

logger = logging.getLogger(__name__)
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


@router.post("/refresh", response_model=List[DeviceResponse])
async def refresh_devices(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> List[Device]:
    """Detect connected Android devices via ADB and sync to database.

    Runs `adb devices` to find connected devices, then queries each
    device for its properties and upserts into the database.

    Returns:
        List of detected devices.
    """
    adb_path = settings.ADB_PATH or "adb"
    detected_devices: List[Device] = []

    try:
        # Run adb devices -l
        proc = await asyncio.create_subprocess_exec(
            adb_path, "devices", "-l",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            logger.error(f"adb devices failed: {stderr.decode()}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"ADB command failed: {stderr.decode().strip()}"
            )

        lines = stdout.decode().strip().split("\n")

        # Mark all existing devices as disconnected first
        existing = await db.execute(select(Device))
        for d in existing.scalars().all():
            d.status = "disconnected"

        # Parse adb output (skip header line)
        for line in lines[1:]:
            line = line.strip()
            if not line:
                continue

            parts = line.split()
            if len(parts) < 2:
                continue

            serial = parts[0]
            adb_status = parts[1]

            # Map ADB status
            if adb_status == "device":
                dev_status = "connected"
            elif adb_status == "unauthorized":
                dev_status = "unauthorized"
            else:
                dev_status = "disconnected"

            # Parse model from key-value pairs (e.g., model:Pixel_7)
            model = serial
            for part in parts[2:]:
                if part.startswith("model:"):
                    model = part.split(":", 1)[1].replace("_", " ")

            # Check if device exists in DB
            result = await db.execute(
                select(Device).where(Device.serial == serial)
            )
            device = result.scalar_one_or_none()

            if device:
                device.status = dev_status
                device.last_seen = datetime.utcnow()
                device.model = model
            else:
                device = Device(
                    serial=serial,
                    model=model,
                    status=dev_status,
                    last_seen=datetime.utcnow()
                )
                db.add(device)

            # Get extra device info if connected
            if dev_status == "connected":
                try:
                    # Get Android version
                    p = await asyncio.create_subprocess_exec(
                        adb_path, "-s", serial, "shell",
                        "getprop", "ro.build.version.release",
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    out, _ = await asyncio.wait_for(p.communicate(), timeout=5)
                    if p.returncode == 0:
                        device.android_version = out.decode().strip()

                    # Get SDK version
                    p = await asyncio.create_subprocess_exec(
                        adb_path, "-s", serial, "shell",
                        "getprop", "ro.build.version.sdk",
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    out, _ = await asyncio.wait_for(p.communicate(), timeout=5)
                    if p.returncode == 0:
                        try:
                            device.sdk_version = int(out.decode().strip())
                        except ValueError:
                            pass

                    # Check if rooted (check for su binary)
                    p = await asyncio.create_subprocess_exec(
                        adb_path, "-s", serial, "shell",
                        "which", "su",
                        stdout=asyncio.subprocess.PIPE,
                        stderr=asyncio.subprocess.PIPE
                    )
                    out, _ = await asyncio.wait_for(p.communicate(), timeout=5)
                    device.is_rooted = p.returncode == 0 and bool(out.decode().strip())

                except asyncio.TimeoutError:
                    logger.warning(f"Timeout getting props for {serial}")
                except Exception as e:
                    logger.warning(f"Error getting props for {serial}: {e}")

            detected_devices.append(device)

        await db.commit()

        # Refresh all to get DB-generated fields
        for d in detected_devices:
            await db.refresh(d)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Device refresh failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Device detection failed: {str(e)}"
        )

    return detected_devices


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
