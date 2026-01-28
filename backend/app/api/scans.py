"""Scan management API endpoints."""

import logging
from typing import List
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

logger = logging.getLogger(__name__)

from ..core.database import get_db, AsyncSessionLocal
from ..models.models import Scan, ScanStatus, APK, Device, User, Finding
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

    # Re-fetch with eager-loaded relationships for async-safe serialization
    result = await db.execute(
        select(Scan)
        .options(selectinload(Scan.apk), selectinload(Scan.device))
        .where(Scan.id == scan.id)
    )
    scan = result.scalar_one()

    return scan


@router.post("/{scan_id}/start", response_model=ScanResponse)
async def start_scan(
    scan_id: UUID,
    background_tasks: BackgroundTasks,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> Scan:
    """Start scan execution.

    Initiates the orchestrator workflow: RECON → ATTACK → DECISION_GATE → EXPLOIT → REPORT

    Args:
        scan_id: Scan UUID.
        background_tasks: FastAPI background tasks.
        request: FastAPI request (to access app.state).
        db: Database session.
        current_user: Current authenticated user.

    Returns:
        Scan object with updated status.

    Raises:
        HTTPException: If scan not found, access denied, or already running.
    """
    # Get scan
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

    # Check if scan is already running or completed
    if scan.status in [ScanStatus.RUNNING, ScanStatus.COMPLETED, ScanStatus.FAILED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Scan is already {scan.status}"
        )

    # Get MissionControl from app state
    mission_control = request.app.state.mission_control

    # Start scan in background (non-blocking)
    scan_id_copy = scan.id

    async def run_scan_workflow():
        """Background task to execute scan workflow."""
        async with AsyncSessionLocal() as bg_db:
            try:
                mission_control.set_db(bg_db)
                await mission_control.start_scan(scan_id=scan_id_copy)
            except Exception as e:
                logger.error(f"Scan workflow failed for {scan_id_copy}: {e}")

    # Queue scan execution
    background_tasks.add_task(run_scan_workflow)

    # Update scan status to running
    scan.status = ScanStatus.RUNNING
    await db.commit()

    # Re-fetch with eager-loaded relationships for async-safe serialization
    result2 = await db.execute(
        select(Scan)
        .options(selectinload(Scan.apk), selectinload(Scan.device))
        .where(Scan.id == scan_id)
    )
    scan = result2.scalar_one()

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
    query = (
        select(Scan)
        .options(selectinload(Scan.apk), selectinload(Scan.device))
        .offset(skip)
        .limit(limit)
        .order_by(Scan.started_at.desc())
    )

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
        select(Scan)
        .options(selectinload(Scan.apk), selectinload(Scan.device))
        .where(Scan.id == scan_id)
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

    # Re-fetch with eager-loaded relationships for async-safe serialization
    result2 = await db.execute(
        select(Scan)
        .options(selectinload(Scan.apk), selectinload(Scan.device))
        .where(Scan.id == scan_id)
    )
    scan = result2.scalar_one()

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
