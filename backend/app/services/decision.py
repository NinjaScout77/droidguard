"""User decision service for exploitation approval gate."""

import asyncio
from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from ..models.models import Scan, Finding, ExploitDecision, FindingStatus
from ..core.config import settings
from ..core.events import EventEmitter


class DecisionService:
    """Service for managing user decisions on exploitation."""

    def __init__(self, event_emitter: EventEmitter):
        """Initialize decision service.

        Args:
            event_emitter: Event emitter for WebSocket notifications
        """
        self.events = event_emitter
        self._pending_decisions: Dict[UUID, asyncio.Future] = {}
        self._decision_timeouts: Dict[UUID, asyncio.Task] = {}

    async def request_decisions(
        self,
        scan_id: UUID,
        findings: List[Finding],
        db: AsyncSession
    ) -> Dict[UUID, ExploitDecision]:
        """Request user decisions for findings.

        This is the CRITICAL USER GATE. Execution blocks here until user responds.

        Args:
            scan_id: Scan identifier
            findings: List of findings requiring decisions
            db: Database session

        Returns:
            Map of finding_id to ExploitDecision

        Raises:
            asyncio.TimeoutError: If timeout expires without user response
        """
        # Update scan status to waiting for user
        await db.execute(
            update(Scan)
            .where(Scan.id == scan_id)
            .values(
                updated_at=datetime.utcnow(),
                metadata=Scan.metadata.op('||')({
                    "decision_gate_entered": datetime.utcnow().isoformat(),
                    "findings_count": len(findings)
                })
            )
        )
        await db.commit()

        # Emit event to UI
        await self.events.emit("user_decision_required", {
            "scan_id": str(scan_id),
            "findings": [self._serialize_finding_for_decision(f) for f in findings],
            "timeout_seconds": settings.DECISION_GATE_TIMEOUT,
            "message": f"🛑 DECISION REQUIRED: Review {len(findings)} findings and approve exploitation approach"
        })

        # Create future for waiting
        decision_future = asyncio.Future()
        self._pending_decisions[scan_id] = decision_future

        # Start timeout timer
        timeout_task = asyncio.create_task(
            self._handle_timeout(scan_id, findings, db)
        )
        self._decision_timeouts[scan_id] = timeout_task

        try:
            # Wait for user response (this blocks the scan)
            decisions = await asyncio.wait_for(
                decision_future,
                timeout=settings.DECISION_GATE_TIMEOUT
            )

            # Cancel timeout task
            timeout_task.cancel()

            return decisions

        except asyncio.TimeoutError:
            # Timeout expired - apply default (skip all)
            await self.events.emit("decision_timeout", {
                "scan_id": str(scan_id),
                "message": "⏱️ Decision timeout - defaulting to SKIP ALL"
            })

            # Apply default decisions
            default_decisions = {
                f.id: ExploitDecision.SKIP for f in findings
            }

            await self._persist_decisions(scan_id, default_decisions, db)

            return default_decisions

        finally:
            # Cleanup
            self._pending_decisions.pop(scan_id, None)
            self._decision_timeouts.pop(scan_id, None)

    async def submit_decisions(
        self,
        scan_id: UUID,
        decisions: Dict[UUID, str],
        db: AsyncSession
    ) -> None:
        """Submit user decisions for a scan.

        Args:
            scan_id: Scan identifier
            decisions: Map of finding_id to decision string
            db: Database session

        Raises:
            ValueError: If scan not waiting for decisions
        """
        if scan_id not in self._pending_decisions:
            raise ValueError(f"Scan {scan_id} is not waiting for decisions")

        # Validate and convert decisions
        validated_decisions = {}
        for finding_id, decision_str in decisions.items():
            try:
                decision = ExploitDecision(decision_str.lower())
                validated_decisions[finding_id] = decision
            except ValueError:
                raise ValueError(f"Invalid decision: {decision_str}")

        # Persist to database
        await self._persist_decisions(scan_id, validated_decisions, db)

        # Update scan metadata
        await db.execute(
            update(Scan)
            .where(Scan.id == scan_id)
            .values(
                updated_at=datetime.utcnow(),
                metadata=Scan.metadata.op('||')({
                    "decision_gate_completed": datetime.utcnow().isoformat(),
                    "decisions_submitted": len(validated_decisions)
                })
            )
        )
        await db.commit()

        # Emit event
        await self.events.emit("decisions_submitted", {
            "scan_id": str(scan_id),
            "decisions_count": len(validated_decisions)
        })

        # Resolve the future to unblock waiting scan
        future = self._pending_decisions.get(scan_id)
        if future and not future.done():
            future.set_result(validated_decisions)

    async def apply_bulk_decision(
        self,
        scan_id: UUID,
        rule: str,
        findings: List[Finding],
        db: AsyncSession
    ) -> Dict[UUID, ExploitDecision]:
        """Apply bulk decision rule to findings.

        Args:
            scan_id: Scan identifier
            rule: Bulk decision rule
            findings: List of findings
            db: Database session

        Returns:
            Map of finding_id to ExploitDecision

        Rules:
            - "skip_all": Skip all findings
            - "approve_safe": Approve tier 0-2, skip tier 3-4
            - "approve_tier_0_1": Approve tier 0-1, skip tier 2+
            - "skip_tier_3_4": Skip tier 3-4, no decision on others
        """
        decisions = {}

        for finding in findings:
            tier = finding.exploitability.get("tier", 0) if finding.exploitability else 0

            if rule == "skip_all":
                decisions[finding.id] = ExploitDecision.SKIP

            elif rule == "approve_safe":
                if tier <= 2:
                    decisions[finding.id] = ExploitDecision.SIMPLE_POC
                else:
                    decisions[finding.id] = ExploitDecision.OFFLINE_GUIDE

            elif rule == "approve_tier_0_1":
                if tier <= 1:
                    decisions[finding.id] = ExploitDecision.SIMPLE_POC
                else:
                    decisions[finding.id] = ExploitDecision.SKIP

            elif rule == "skip_tier_3_4":
                if tier >= 3:
                    decisions[finding.id] = ExploitDecision.OFFLINE_GUIDE
                # No decision for others - manual required

            else:
                raise ValueError(f"Unknown bulk decision rule: {rule}")

        return decisions

    async def get_pending_decisions(
        self,
        scan_id: UUID,
        db: AsyncSession
    ) -> Optional[Dict[str, Any]]:
        """Get pending decision request for a scan.

        Args:
            scan_id: Scan identifier
            db: Database session

        Returns:
            Pending decision info or None
        """
        if scan_id not in self._pending_decisions:
            return None

        # Get findings without decisions
        result = await db.execute(
            select(Finding)
            .where(Finding.scan_id == scan_id)
            .where(Finding.user_decision == None)
        )
        findings = result.scalars().all()

        return {
            "scan_id": str(scan_id),
            "findings": [self._serialize_finding_for_decision(f) for f in findings],
            "timeout_remaining": self._get_timeout_remaining(scan_id)
        }

    async def _persist_decisions(
        self,
        scan_id: UUID,
        decisions: Dict[UUID, ExploitDecision],
        db: AsyncSession
    ) -> None:
        """Persist decisions to database.

        Args:
            scan_id: Scan identifier
            decisions: Map of finding_id to decision
            db: Database session
        """
        for finding_id, decision in decisions.items():
            await db.execute(
                update(Finding)
                .where(Finding.id == finding_id)
                .where(Finding.scan_id == scan_id)
                .values(
                    user_decision=decision,
                    updated_at=datetime.utcnow()
                )
            )
        await db.commit()

    async def _handle_timeout(
        self,
        scan_id: UUID,
        findings: List[Finding],
        db: AsyncSession
    ) -> None:
        """Handle decision timeout.

        Args:
            scan_id: Scan identifier
            findings: Findings awaiting decisions
            db: Database session
        """
        await asyncio.sleep(settings.DECISION_GATE_TIMEOUT)

        # If we get here, timeout expired
        if scan_id in self._pending_decisions:
            future = self._pending_decisions[scan_id]
            if not future.done():
                # Set timeout exception
                future.set_exception(asyncio.TimeoutError("Decision gate timeout"))

    def _serialize_finding_for_decision(self, finding: Finding) -> Dict[str, Any]:
        """Serialize finding for decision UI.

        Args:
            finding: Finding to serialize

        Returns:
            Finding data for UI
        """
        exploitability = finding.exploitability or {}

        return {
            "id": str(finding.id),
            "title": finding.title,
            "description": finding.description,
            "severity": finding.severity.value,
            "category": finding.category,
            "affected_component": finding.affected_component,
            "evidence": finding.evidence,
            "exploitability": {
                "exploitable": exploitability.get("exploitable", False),
                "tier": exploitability.get("tier", 0),
                "confidence": exploitability.get("confidence", 0.0),
                "reasoning": exploitability.get("reasoning", ""),
                "safe_poc_possible": exploitability.get("safe_poc_possible", False)
            },
            "cvss_score": finding.cvss_score,
            "recommended_decision": self._recommend_decision(finding)
        }

    def _recommend_decision(self, finding: Finding) -> str:
        """Recommend decision for finding based on tier.

        Args:
            finding: Finding to analyze

        Returns:
            Recommended decision
        """
        exploitability = finding.exploitability or {}
        tier = exploitability.get("tier", 0)

        if tier == 0:
            return "skip"  # Detection only, no PoC needed
        elif tier <= 2 and exploitability.get("safe_poc_possible", False):
            return "simple_poc"  # Safe to automate
        elif tier >= 3:
            return "offline_guide"  # Manual exploitation only
        else:
            return "skip"  # Default safe

    def _get_timeout_remaining(self, scan_id: UUID) -> int:
        """Get remaining timeout seconds.

        Args:
            scan_id: Scan identifier

        Returns:
            Remaining seconds
        """
        # Simplified - would need to track start time
        return settings.DECISION_GATE_TIMEOUT


# Global decision service instance (initialized in main.py)
decision_service: Optional[DecisionService] = None


def get_decision_service() -> DecisionService:
    """Get global decision service instance.

    Returns:
        DecisionService instance

    Raises:
        RuntimeError: If service not initialized
    """
    if decision_service is None:
        raise RuntimeError("DecisionService not initialized")
    return decision_service
