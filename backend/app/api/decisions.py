"""Decision API endpoints for user exploitation approval."""

from typing import Dict, Any, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, Field

from ..core.database import get_db
from ..api.dependencies import get_current_user
from ..models.models import User, Scan, Finding, ExploitDecision
from ..services.decision import get_decision_service


router = APIRouter()


class DecisionRequest(BaseModel):
    """Request model for submitting decisions."""

    decisions: Dict[str, str] = Field(
        ...,
        description="Map of finding_id to decision (skip, simple_poc, offline_guide)"
    )


class BulkDecisionRequest(BaseModel):
    """Request model for applying bulk decisions."""

    rule: str = Field(
        ...,
        description="Bulk decision rule (skip_all, approve_safe, approve_tier_0_1, skip_tier_3_4)"
    )


class DecisionResponse(BaseModel):
    """Response model for decision operations."""

    scan_id: str
    decisions_count: int
    message: str


@router.get("/scans/{scan_id}/decisions")
async def get_pending_decisions(
    scan_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get pending decision request for a scan.

    Returns all findings awaiting user decisions.

    Args:
        scan_id: Scan identifier
        current_user: Authenticated user
        db: Database session

    Returns:
        Pending decisions info

    Raises:
        HTTPException: If scan not found or not owned by user
    """
    # Verify scan ownership
    result = await db.execute(
        select(Scan).where(Scan.id == scan_id)
    )
    scan = result.scalar_one_or_none()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )

    # Check ownership (simplified - should check team membership)
    if scan.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this scan"
        )

    # Get pending decisions from service
    decision_service = get_decision_service()
    pending = await decision_service.get_pending_decisions(scan_id, db)

    if not pending:
        # No pending decisions - check if already decided
        result = await db.execute(
            select(Finding)
            .where(Finding.scan_id == scan_id)
        )
        findings = result.scalars().all()

        all_decided = all(f.user_decision is not None for f in findings)

        return {
            "scan_id": str(scan_id),
            "pending": False,
            "all_decided": all_decided,
            "message": "All decisions submitted" if all_decided else "No pending decisions"
        }

    return {
        "scan_id": str(scan_id),
        "pending": True,
        **pending
    }


@router.post("/scans/{scan_id}/decisions", response_model=DecisionResponse)
async def submit_decisions(
    scan_id: UUID,
    decision_request: DecisionRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> DecisionResponse:
    """Submit user decisions for findings.

    This unblocks the scan to proceed to exploitation phase.

    Args:
        scan_id: Scan identifier
        request: Decision request with finding decisions
        current_user: Authenticated user
        db: Database session

    Returns:
        Decision response

    Raises:
        HTTPException: If scan not found, not authorized, or invalid decisions
    """
    # Verify scan ownership
    result = await db.execute(
        select(Scan).where(Scan.id == scan_id)
    )
    scan = result.scalar_one_or_none()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )

    if scan.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this scan"
        )

    # Convert finding IDs from strings to UUIDs
    decisions = {}
    for finding_id_str, decision_str in decision_request.decisions.items():
        try:
            finding_id = UUID(finding_id_str)
            decisions[finding_id] = decision_str
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid finding ID: {finding_id_str}"
            )

    # Submit decisions via service
    decision_service = get_decision_service()
    try:
        await decision_service.submit_decisions(scan_id, decisions, db)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # CRITICAL: Unblock Decision Gate in orchestrator
    # This resolves the Future that's blocking the scan workflow
    mission_control = request.app.state.mission_control
    try:
        await mission_control.provide_decisions(scan_id, decisions)
    except Exception as e:
        # Log but don't fail - decisions are already saved
        import logging
        logging.warning(f"Failed to notify orchestrator: {e}")

    return DecisionResponse(
        scan_id=str(scan_id),
        decisions_count=len(decisions),
        message=f"✅ Decisions submitted for {len(decisions)} findings. Scan will continue."
    )


@router.post("/scans/{scan_id}/decisions/bulk", response_model=DecisionResponse)
async def apply_bulk_decision(
    scan_id: UUID,
    bulk_request: BulkDecisionRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> DecisionResponse:
    """Apply bulk decision rule to all findings.

    Bulk rules:
    - skip_all: Skip all findings
    - approve_safe: Approve tier 0-2, skip tier 3-4
    - approve_tier_0_1: Approve tier 0-1, skip tier 2+
    - skip_tier_3_4: Skip tier 3-4, require manual for others

    Args:
        scan_id: Scan identifier
        request: Bulk decision request
        current_user: Authenticated user
        db: Database session

    Returns:
        Decision response

    Raises:
        HTTPException: If scan not found or not authorized
    """
    # Verify scan ownership
    result = await db.execute(
        select(Scan).where(Scan.id == scan_id)
    )
    scan = result.scalar_one_or_none()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )

    if scan.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this scan"
        )

    # Get all findings
    result = await db.execute(
        select(Finding)
        .where(Finding.scan_id == scan_id)
        .where(Finding.user_decision == None)
    )
    findings = result.scalars().all()

    if not findings:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No findings awaiting decisions"
        )

    # Apply bulk rule
    decision_service = get_decision_service()
    try:
        bulk_decisions = await decision_service.apply_bulk_decision(
            scan_id,
            bulk_request.rule,
            findings,
            db
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Submit decisions
    await decision_service.submit_decisions(scan_id, bulk_decisions, db)

    # CRITICAL: Unblock Decision Gate in orchestrator
    mission_control = request.app.state.mission_control
    try:
        await mission_control.provide_decisions(scan_id, bulk_decisions)
    except Exception as e:
        # Log but don't fail - decisions are already saved
        import logging
        logging.warning(f"Failed to notify orchestrator: {e}")

    return DecisionResponse(
        scan_id=str(scan_id),
        decisions_count=len(bulk_decisions),
        message=f"✅ Bulk rule '{bulk_request.rule}' applied to {len(bulk_decisions)} findings"
    )


@router.get("/scans/{scan_id}/findings/{finding_id}")
async def get_finding_detail(
    scan_id: UUID,
    finding_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Get detailed information for a specific finding.

    Args:
        scan_id: Scan identifier
        finding_id: Finding identifier
        current_user: Authenticated user
        db: Database session

    Returns:
        Finding details

    Raises:
        HTTPException: If finding not found or not authorized
    """
    result = await db.execute(
        select(Finding)
        .where(Finding.id == finding_id)
        .where(Finding.scan_id == scan_id)
    )
    finding = result.scalar_one_or_none()

    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found"
        )

    # Verify scan ownership
    result = await db.execute(
        select(Scan).where(Scan.id == scan_id)
    )
    scan = result.scalar_one_or_none()

    if scan and scan.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized"
        )

    return {
        "id": str(finding.id),
        "title": finding.title,
        "description": finding.description,
        "severity": finding.severity.value,
        "category": finding.category,
        "affected_component": finding.affected_component,
        "evidence": finding.evidence,
        "exploitability": finding.exploitability,
        "cvss_score": finding.cvss_score,
        "user_decision": finding.user_decision.value if finding.user_decision else None,
        "status": finding.status.value,
        "detection_walkthrough": finding.detection_walkthrough,
        "exploitation_walkthrough": finding.exploitation_walkthrough,
        "remediation": finding.remediation,
        "created_at": finding.created_at.isoformat(),
        "updated_at": finding.updated_at.isoformat()
    }
