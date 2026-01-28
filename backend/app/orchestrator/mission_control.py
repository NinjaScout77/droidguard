"""Mission Control - Main orchestration engine for DroidGuard AI v2.0.

Coordinates agent execution, manages handoffs, enforces decision gates,
and maintains scan state.
"""

import asyncio
import os
from typing import Dict, Any, Optional, List
from uuid import UUID
from datetime import datetime
import logging

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from .workflow import ScanState, ScanWorkflow, StateTransition
from ..models.models import Scan, ScanStatus, APK, Device, Finding, FindingSeverity, FindingStatus, ExploitDecision
from ..agents.base import AgentConfig, AgentStatus, BaseAgent
from ..agents.recon import ReconAgent
from ..agents.attack import AttackAgent
from ..agents.exploit import ExploitAgent
from ..agents.report import ReportAgent
from ..core.events import EventEmitter
from ..llm.client import LLMClient
from ..memory.manager import MemoryManager
from ..mcp.router import tool_router

logger = logging.getLogger(__name__)


class MissionControl:
    """Central orchestrator for scan execution.

    Responsibilities:
    - Coordinate agent lifecycle
    - Manage state transitions
    - Handle handoffs between agents
    - Enforce Decision Gate (blocking)
    - Emit real-time progress events
    - Handle timeouts and failures
    - Maintain context between agents
    """

    def __init__(
        self,
        event_emitter: EventEmitter,
        decision_service: Optional[Any] = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """Initialize Mission Control.

        Args:
            event_emitter: Event emitter for WebSocket broadcasts
            decision_service: Decision service for user approval workflow
            config: Optional configuration overrides
        """
        self.db: Optional[AsyncSession] = None  # Set via initialize() or per-request
        self.events = event_emitter
        self.decision_service = decision_service
        self.config = config or {}

        # Active scans
        self.active_scans: Dict[UUID, Dict[str, Any]] = {}

        # Decision gate futures for blocking
        self.decision_futures: Dict[UUID, asyncio.Future] = {}

        # State transition history
        self.transition_history: Dict[UUID, List[StateTransition]] = {}

        # Timeouts (in seconds)
        self.agent_timeout = self.config.get("agent_timeout", 1800)  # 30 minutes
        self.decision_gate_timeout = self.config.get("decision_gate_timeout", 3600)  # 1 hour

    async def initialize(self) -> None:
        """Initialize Mission Control.

        Called during application startup.
        """
        logger.info("MissionControl initialized")

    async def shutdown(self) -> None:
        """Shutdown Mission Control.

        Called during application shutdown. Cleans up active scans.
        """
        logger.info("MissionControl shutting down")
        # Cancel any active scans
        for scan_id in list(self.active_scans.keys()):
            try:
                await self.cancel_scan(scan_id, "Application shutdown")
            except Exception as e:
                logger.error(f"Error cancelling scan {scan_id} during shutdown: {e}")

    def set_db(self, db: AsyncSession) -> None:
        """Set the database session for operations.

        Args:
            db: Database session to use
        """
        self.db = db

    async def start_scan(self, scan_id: UUID) -> None:
        """Start a scan workflow.

        Args:
            scan_id: ID of scan to start
        """
        try:
            # Load scan from database
            result = await self.db.execute(
                select(Scan).where(Scan.id == scan_id)
            )
            scan = result.scalar_one_or_none()

            if not scan:
                raise ValueError(f"Scan {scan_id} not found")

            logger.info(f"Starting scan {scan_id}")

            # Load APK and Device for context
            apk_result = await self.db.execute(select(APK).where(APK.id == scan.apk_id))
            apk = apk_result.scalar_one_or_none()
            device_result = await self.db.execute(select(Device).where(Device.id == scan.device_id))
            device = device_result.scalar_one_or_none()

            # Validate APK exists and has file_path
            if not apk:
                raise ValueError(f"APK {scan.apk_id} not found in database")

            if not apk.file_path:
                raise ValueError(f"APK {scan.apk_id} does not have a file_path set. Please re-upload the APK.")

            if not os.path.exists(apk.file_path):
                raise ValueError(f"APK file not found on disk: {apk.file_path}")

            # Build context with data agents need
            context = {
                "apk_path": apk.file_path,
                "package_name": apk.package_name,
                "build_type": scan.build_type or "production",
                "categories": scan.categories or [],
                "autonomy_level": scan.autonomy_level or "manual",
                "device_serial": device.serial if device else "",
                "device_id": str(device.id) if device else "",
                "api_testing_enabled": True,
                "binary_analysis_enabled": False,
            }

            # Initialize scan tracking
            self.active_scans[scan_id] = {
                "scan": scan,
                "current_state": ScanState.INITIALIZING,
                "current_agent": None,
                "context": context,
                "started_at": datetime.utcnow(),
            }
            self.transition_history[scan_id] = []

            # Emit start event
            await self._emit_event(scan_id, "scan_started", {
                "scan_id": str(scan_id),
                "status": "started"
            })

            # Transition to RECON
            await self._transition_to_state(scan_id, ScanState.RECON, "system", "Starting reconnaissance")

        except Exception as e:
            logger.error(f"Failed to start scan {scan_id}: {str(e)}")
            await self._handle_failure(scan_id, f"Scan startup failed: {str(e)}")
            raise

    async def _transition_to_state(
        self,
        scan_id: UUID,
        new_state: ScanState,
        triggered_by: str,
        reason: Optional[str] = None
    ) -> None:
        """Transition scan to a new state.

        Args:
            scan_id: Scan ID
            new_state: Target state
            triggered_by: Who triggered the transition
            reason: Optional reason for transition
        """
        if scan_id not in self.active_scans:
            raise ValueError(f"Scan {scan_id} not active")

        scan_data = self.active_scans[scan_id]
        current_state = scan_data["current_state"]

        # Validate transition
        if not ScanWorkflow.is_valid_transition(current_state, new_state):
            raise ValueError(
                f"Invalid transition from {current_state} to {new_state}"
            )

        logger.info(f"Scan {scan_id}: {current_state} → {new_state}")

        # Record transition
        transition = StateTransition(
            from_state=current_state,
            to_state=new_state,
            timestamp=datetime.utcnow(),
            triggered_by=triggered_by,
            reason=reason
        )
        self.transition_history[scan_id].append(transition)

        # Update scan data
        scan_data["current_state"] = new_state
        scan_data["previous_state"] = current_state

        # Update database
        await self._update_scan_state(scan_id, new_state)

        # Emit state change event
        await self._emit_event(scan_id, "state_changed", {
            "scan_id": str(scan_id),
            "from_state": current_state.value,
            "to_state": new_state.value,
            "progress": ScanWorkflow.get_progress_percentage(new_state),
            "description": ScanWorkflow.get_state_description(new_state)
        })

        # Execute state-specific logic
        await self._handle_state_entry(scan_id, new_state)

    async def _handle_state_entry(self, scan_id: UUID, state: ScanState) -> None:
        """Handle entry into a specific state.

        Args:
            scan_id: Scan ID
            state: State being entered
        """
        if ScanWorkflow.is_agent_state(state):
            # Execute agent for this state
            await self._execute_agent(scan_id, state)
        elif state == ScanState.DECISION_GATE:
            # Block and wait for user decisions
            await self._handle_decision_gate(scan_id)
        elif ScanWorkflow.is_terminal(state):
            # Cleanup and finalize
            await self._finalize_scan(scan_id, state)

    async def _execute_agent(self, scan_id: UUID, state: ScanState) -> None:
        """Execute the agent for a given state.

        Args:
            scan_id: Scan ID
            state: State (determines which agent to run)
        """
        agent_type = ScanWorkflow.get_agent_for_state(state)
        if not agent_type:
            logger.error(f"No agent for state {state}")
            await self._handle_failure(scan_id, f"No agent for state {state}")
            return

        scan_data = self.active_scans[scan_id]
        scan = scan_data["scan"]

        logger.info(f"Executing {agent_type} agent for scan {scan_id}")

        try:
            # Create agent
            agent = await self._create_agent(agent_type, scan_id)
            scan_data["current_agent"] = agent

            # Emit agent start event
            await self._emit_event(scan_id, "agent_started", {
                "scan_id": str(scan_id),
                "agent_type": agent_type,
                "state": state.value
            })

            # Initialize agent with context
            context = scan_data.get("context", {})
            await agent.initialize(context)

            # Execute agent with timeout
            result = await asyncio.wait_for(
                agent.execute(),
                timeout=self.agent_timeout
            )

            logger.info(f"Agent {agent_type} completed for scan {scan_id}")

            # Store result in context
            scan_data["context"][f"{agent_type}_result"] = result.metrics

            # Emit agent completion event
            await self._emit_event(scan_id, "agent_completed", {
                "scan_id": str(scan_id),
                "agent_type": agent_type,
                "success": result.status == AgentStatus.COMPLETED,
                "metrics": result.metrics
            })

            # Determine next state based on agent result
            await self._determine_next_state(scan_id, agent_type, result)

        except asyncio.TimeoutError:
            logger.error(f"Agent {agent_type} timed out for scan {scan_id}")
            await self._handle_failure(scan_id, f"Agent {agent_type} timed out")

        except Exception as e:
            logger.error(f"Agent {agent_type} failed for scan {scan_id}: {str(e)}")
            await self._handle_failure(scan_id, f"Agent {agent_type} failed: {str(e)}")

    async def _create_agent(self, agent_type: str, scan_id: UUID) -> BaseAgent:
        """Create an agent instance.

        Args:
            agent_type: Type of agent to create
            scan_id: Scan ID

        Returns:
            Initialized agent instance
        """
        # TODO: Inject proper dependencies (LLM, memory, tools, events)
        # For now, create with minimal config
        config = AgentConfig()

        agent_classes = {
            "recon": ReconAgent,
            "attack": AttackAgent,
            "exploit": ExploitAgent,
            "report": ReportAgent,
        }

        agent_class = agent_classes.get(agent_type)
        if not agent_class:
            raise ValueError(f"Unknown agent type: {agent_type}")

        # Create per-agent dependencies
        try:
            llm_client = LLMClient()
        except ValueError as e:
            raise ValueError(f"Failed to initialize LLM client: {str(e)}")

        # Validate LLM is healthy
        is_healthy = await llm_client.health_check()
        if not is_healthy:
            raise ValueError(
                f"LLM service is not available. "
                f"Please ensure Ollama is running at {llm_client.base_url} "
                f"and model '{llm_client.model}' is installed."
            )

        memory_manager = MemoryManager(scan_id=scan_id)

        return agent_class(
            scan_id=scan_id,
            config=config,
            llm_client=llm_client,
            memory_manager=memory_manager,
            tool_router=tool_router,
            event_emitter=self.events
        )

    async def _determine_next_state(
        self,
        scan_id: UUID,
        agent_type: str,
        result: Any
    ) -> None:
        """Determine next state based on agent result.

        Args:
            scan_id: Scan ID
            agent_type: Agent that just completed
            result: Agent execution result
        """
        scan_data = self.active_scans[scan_id]
        current_state = scan_data["current_state"]

        # Determine next state based on agent
        if agent_type == "recon":
            # Recon → Attack
            await self._transition_to_state(
                scan_id,
                ScanState.ATTACK,
                "system",
                "Reconnaissance complete"
            )

        elif agent_type == "attack":
            # Attack → Decision Gate (if findings) or Report (if no findings)
            findings_count = len(result.findings) if result.findings else 0

            # Persist findings to database
            if findings_count > 0:
                await self._persist_findings(scan_id, result.findings)

                await self._transition_to_state(
                    scan_id,
                    ScanState.DECISION_GATE,
                    "system",
                    f"Found {findings_count} findings - user approval required"
                )
            else:
                # Skip exploitation if no findings
                await self._transition_to_state(
                    scan_id,
                    ScanState.REPORT,
                    "system",
                    "No findings - skipping exploitation"
                )

        elif agent_type == "exploit":
            # Exploit → Report
            await self._transition_to_state(
                scan_id,
                ScanState.REPORT,
                "system",
                "Exploitation complete"
            )

        elif agent_type == "report":
            # Report → Completed
            await self._transition_to_state(
                scan_id,
                ScanState.COMPLETED,
                "system",
                "Report generation complete"
            )

    async def _persist_findings(self, scan_id: UUID, findings_list: List[Any]) -> None:
        """Persist findings from agent to database.

        Converts agent Finding (dataclass) objects to SQLAlchemy Finding models
        and saves them to the database.

        Args:
            scan_id: Scan ID
            findings_list: List of Finding dataclass objects from agent
        """
        if not findings_list:
            logger.info(f"No findings to persist for scan {scan_id}")
            return

        logger.info(f"Persisting {len(findings_list)} findings to database for scan {scan_id}")

        for finding in findings_list:
            try:
                # Map severity string to enum
                severity_map = {
                    "critical": FindingSeverity.CRITICAL,
                    "high": FindingSeverity.HIGH,
                    "medium": FindingSeverity.MEDIUM,
                    "low": FindingSeverity.LOW,
                    "info": FindingSeverity.INFO
                }
                severity = severity_map.get(finding.severity.lower(), FindingSeverity.MEDIUM)

                # Extract exploitability info
                exploitability_data = finding.exploitability if finding.exploitability else {}

                # Create database Finding object
                db_finding = Finding(
                    scan_id=scan_id,
                    test_id=finding.test_id,
                    title=finding.title,
                    description=finding.description,
                    technical_details=finding.technical_details,
                    category=finding.category,
                    severity=severity,
                    cvss_score=finding.cvss_score,
                    cwe_id=finding.cwe_id,
                    owasp_category=finding.owasp_category,
                    affected_component=finding.affected_component,
                    affected_file=finding.affected_file,
                    affected_line=finding.affected_line,
                    remediation=finding.remediation,
                    references=finding.references or [],
                    evidence=finding.evidence or {},
                    exploitability=exploitability_data,
                    status=FindingStatus.OPEN,
                    confidence=int(exploitability_data.get("confidence", 0.5) * 100) if exploitability_data else 50
                )

                self.db.add(db_finding)

            except Exception as e:
                logger.error(f"Failed to persist finding {finding.id}: {str(e)}")
                continue

        try:
            await self.db.commit()
            logger.info(f"Successfully persisted {len(findings_list)} findings for scan {scan_id}")
        except Exception as e:
            logger.error(f"Failed to commit findings to database: {str(e)}")
            await self.db.rollback()
            raise

    async def _handle_decision_gate(self, scan_id: UUID) -> None:
        """Handle Decision Gate - BLOCKS until user responds.

        Args:
            scan_id: Scan ID
        """
        logger.info(f"Scan {scan_id} entering Decision Gate - blocking for user input")

        # Emit decision gate event
        await self._emit_event(scan_id, "decision_gate_entered", {
            "scan_id": str(scan_id),
            "message": "Waiting for user decisions on findings",
            "blocking": True
        })

        # Create a future to block on
        decision_future = asyncio.Future()
        self.decision_futures[scan_id] = decision_future

        try:
            # Wait for user decisions with timeout
            decisions = await asyncio.wait_for(
                decision_future,
                timeout=self.decision_gate_timeout
            )

            logger.info(f"Received user decisions for scan {scan_id}")

            # Store decisions in context
            scan_data = self.active_scans[scan_id]
            scan_data["context"]["user_decisions"] = decisions

            # Check if any findings approved for exploitation
            approved_count = sum(
                1 for d in decisions.values()
                if d in [ExploitDecision.SIMPLE_POC, ExploitDecision.OFFLINE_GUIDE]
            )

            if approved_count > 0:
                # Proceed to exploitation
                await self._transition_to_state(
                    scan_id,
                    ScanState.EXPLOIT,
                    "user",
                    f"User approved {approved_count} findings for exploitation"
                )
            else:
                # Skip exploitation
                await self._transition_to_state(
                    scan_id,
                    ScanState.REPORT,
                    "user",
                    "User skipped all findings - proceeding to report"
                )

        except asyncio.TimeoutError:
            logger.warning(f"Decision gate timed out for scan {scan_id}")
            await self._emit_event(scan_id, "decision_gate_timeout", {
                "scan_id": str(scan_id),
                "message": "Decision gate timed out - defaulting to SKIP all"
            })

            # Default to skipping all findings
            await self._transition_to_state(
                scan_id,
                ScanState.REPORT,
                "system",
                "Decision gate timed out - proceeding to report"
            )

        finally:
            # Cleanup future
            if scan_id in self.decision_futures:
                del self.decision_futures[scan_id]

    async def provide_decisions(
        self,
        scan_id: UUID,
        decisions: Dict[str, ExploitDecision]
    ) -> None:
        """Provide user decisions to unblock Decision Gate.

        This method is called by the API when user submits decisions.

        Args:
            scan_id: Scan ID
            decisions: Dict mapping finding_id -> ExploitDecision
        """
        if scan_id not in self.decision_futures:
            raise ValueError(f"Scan {scan_id} not waiting for decisions")

        future = self.decision_futures[scan_id]
        if not future.done():
            future.set_result(decisions)
            logger.info(f"Decisions provided for scan {scan_id}")

    async def pause_scan(self, scan_id: UUID, reason: Optional[str] = None) -> None:
        """Pause a running scan.

        Args:
            scan_id: Scan ID
            reason: Optional reason for pause
        """
        if scan_id not in self.active_scans:
            raise ValueError(f"Scan {scan_id} not active")

        scan_data = self.active_scans[scan_id]
        current_state = scan_data["current_state"]

        if current_state == ScanState.PAUSED:
            logger.warning(f"Scan {scan_id} already paused")
            return

        logger.info(f"Pausing scan {scan_id}")

        # Stop current agent if running
        agent = scan_data.get("current_agent")
        if agent:
            await agent.pause()

        await self._transition_to_state(scan_id, ScanState.PAUSED, "user", reason or "User paused scan")

    async def resume_scan(self, scan_id: UUID) -> None:
        """Resume a paused scan.

        Args:
            scan_id: Scan ID
        """
        if scan_id not in self.active_scans:
            raise ValueError(f"Scan {scan_id} not active")

        scan_data = self.active_scans[scan_id]

        if scan_data["current_state"] != ScanState.PAUSED:
            raise ValueError(f"Scan {scan_id} is not paused")

        logger.info(f"Resuming scan {scan_id}")

        # Get state we were in before pause
        previous_state = scan_data.get("previous_state")
        if not previous_state:
            raise ValueError(f"Cannot determine resume state for scan {scan_id}")

        await self._transition_to_state(scan_id, ScanState.RESUMING, "user", "Resuming scan")
        await self._transition_to_state(scan_id, previous_state, "system", "Resumed to previous state")

    async def cancel_scan(self, scan_id: UUID, reason: Optional[str] = None) -> None:
        """Cancel a scan.

        Args:
            scan_id: Scan ID
            reason: Optional cancellation reason
        """
        if scan_id not in self.active_scans:
            raise ValueError(f"Scan {scan_id} not active")

        logger.info(f"Cancelling scan {scan_id}")

        # Stop current agent
        scan_data = self.active_scans[scan_id]
        agent = scan_data.get("current_agent")
        if agent:
            await agent.terminate()

        await self._transition_to_state(scan_id, ScanState.CANCELLED, "user", reason or "User cancelled scan")

    async def _handle_failure(self, scan_id: UUID, error: str) -> None:
        """Handle scan failure.

        Args:
            scan_id: Scan ID
            error: Error message
        """
        logger.error(f"Scan {scan_id} failed: {error}")

        # Update database with error
        await self.db.execute(
            update(Scan)
            .where(Scan.id == scan_id)
            .values(
                status=ScanStatus.FAILED,
                error_message=error,
                completed_at=datetime.utcnow()
            )
        )
        await self.db.commit()

        # Emit failure event
        await self._emit_event(scan_id, "scan_failed", {
            "scan_id": str(scan_id),
            "error": error
        })

        # Transition to FAILED
        if scan_id in self.active_scans:
            await self._transition_to_state(scan_id, ScanState.FAILED, "system", error)

    async def _finalize_scan(self, scan_id: UUID, final_state: ScanState) -> None:
        """Finalize a scan in terminal state.

        Args:
            scan_id: Scan ID
            final_state: Terminal state (COMPLETED, FAILED, CANCELLED)
        """
        logger.info(f"Finalizing scan {scan_id} with state {final_state}")

        # Emit final event
        await self._emit_event(scan_id, "scan_completed", {
            "scan_id": str(scan_id),
            "final_state": final_state.value,
            "completed_at": datetime.utcnow().isoformat()
        })

        # Cleanup tracking
        if scan_id in self.active_scans:
            del self.active_scans[scan_id]
        if scan_id in self.decision_futures:
            del self.decision_futures[scan_id]

    async def _update_scan_state(self, scan_id: UUID, state: ScanState) -> None:
        """Update scan state in database.

        Args:
            scan_id: Scan ID
            state: New state
        """
        # Map ScanState to ScanStatus
        status_mapping = {
            ScanState.INITIALIZING: ScanStatus.PENDING,
            ScanState.QUEUED: ScanStatus.PENDING,
            ScanState.RECON: ScanStatus.RUNNING,
            ScanState.ATTACK: ScanStatus.RUNNING,
            ScanState.DECISION_GATE: ScanStatus.WAITING_USER,
            ScanState.EXPLOIT: ScanStatus.RUNNING,
            ScanState.REPORT: ScanStatus.RUNNING,
            ScanState.PAUSED: ScanStatus.PAUSED,
            ScanState.RESUMING: ScanStatus.RUNNING,
            ScanState.COMPLETED: ScanStatus.COMPLETED,
            ScanState.FAILED: ScanStatus.FAILED,
            ScanState.CANCELLED: ScanStatus.FAILED,  # Map to FAILED in DB
        }

        db_status = status_mapping.get(state, ScanStatus.RUNNING)
        progress = ScanWorkflow.get_progress_percentage(state)
        agent = ScanWorkflow.get_agent_for_state(state)

        update_values = {
            "status": db_status,
            "progress": progress,
            "current_phase": state.value,
        }

        if agent:
            update_values["current_agent"] = agent

        if ScanWorkflow.is_terminal(state):
            update_values["completed_at"] = datetime.utcnow()

        await self.db.execute(
            update(Scan)
            .where(Scan.id == scan_id)
            .values(**update_values)
        )
        await self.db.commit()

    async def _emit_event(
        self,
        scan_id: UUID,
        event_type: str,
        data: Dict[str, Any]
    ) -> None:
        """Emit WebSocket event for scan.

        Args:
            scan_id: Scan ID
            event_type: Event type
            data: Event data
        """
        await self.events.emit(f"scan:{scan_id}", {
            "type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        })
