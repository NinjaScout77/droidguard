"""Scan workflow state machine for DroidGuard AI v2.0.

This module defines the scan workflow states and valid state transitions.
"""

import enum
from typing import Dict, List, Optional, Set
from dataclasses import dataclass
from datetime import datetime


class ScanState(str, enum.Enum):
    """Scan workflow states.

    Workflow progression:
    INITIALIZING → RECON → ATTACK → DECISION_GATE → EXPLOIT → REPORT → COMPLETED

    DECISION_GATE is mandatory and blocks until user responds.
    """

    # Initial states
    INITIALIZING = "initializing"       # Setting up scan environment
    QUEUED = "queued"                   # Waiting for resources

    # Agent execution states
    RECON = "recon"                     # Reconnaissance agent running
    ATTACK = "attack"                   # Attack agent running (detection)
    DECISION_GATE = "decision_gate"     # BLOCKING - waiting for user decisions
    EXPLOIT = "exploit"                 # Exploit agent running (user-approved)
    REPORT = "report"                   # Report agent generating final report

    # Terminal states
    COMPLETED = "completed"             # Scan finished successfully
    FAILED = "failed"                   # Scan failed with error
    CANCELLED = "cancelled"             # User cancelled scan

    # Control states
    PAUSED = "paused"                   # User paused scan
    RESUMING = "resuming"               # Resuming from pause


@dataclass
class StateTransition:
    """Represents a state transition with metadata."""

    from_state: ScanState
    to_state: ScanState
    timestamp: datetime
    triggered_by: str  # "system" | "user" | "agent" | "error"
    reason: Optional[str] = None
    metadata: Optional[Dict] = None


class ScanWorkflow:
    """State machine for scan workflow management.

    Manages valid state transitions and enforces workflow rules.
    """

    # Valid state transitions
    VALID_TRANSITIONS: Dict[ScanState, Set[ScanState]] = {
        ScanState.INITIALIZING: {
            ScanState.QUEUED,
            ScanState.RECON,
            ScanState.FAILED,
            ScanState.CANCELLED,
        },
        ScanState.QUEUED: {
            ScanState.RECON,
            ScanState.FAILED,
            ScanState.CANCELLED,
        },
        ScanState.RECON: {
            ScanState.ATTACK,
            ScanState.PAUSED,
            ScanState.FAILED,
            ScanState.CANCELLED,
        },
        ScanState.ATTACK: {
            ScanState.DECISION_GATE,
            ScanState.REPORT,  # Skip decision gate if no findings
            ScanState.PAUSED,
            ScanState.FAILED,
            ScanState.CANCELLED,
        },
        ScanState.DECISION_GATE: {
            ScanState.EXPLOIT,      # User approved exploitation
            ScanState.REPORT,        # User skipped all or no exploitable findings
            ScanState.PAUSED,
            ScanState.FAILED,
            ScanState.CANCELLED,
        },
        ScanState.EXPLOIT: {
            ScanState.REPORT,
            ScanState.PAUSED,
            ScanState.FAILED,
            ScanState.CANCELLED,
        },
        ScanState.REPORT: {
            ScanState.COMPLETED,
            ScanState.FAILED,
            ScanState.CANCELLED,
        },
        ScanState.PAUSED: {
            ScanState.RESUMING,
            ScanState.CANCELLED,
        },
        ScanState.RESUMING: {
            ScanState.RECON,
            ScanState.ATTACK,
            ScanState.DECISION_GATE,
            ScanState.EXPLOIT,
            ScanState.REPORT,
            ScanState.FAILED,
        },
        ScanState.COMPLETED: set(),  # Terminal state
        ScanState.FAILED: set(),     # Terminal state
        ScanState.CANCELLED: set(),  # Terminal state
    }

    # Blocking states that require external input
    BLOCKING_STATES = {ScanState.DECISION_GATE, ScanState.PAUSED}

    # Terminal states that end the workflow
    TERMINAL_STATES = {ScanState.COMPLETED, ScanState.FAILED, ScanState.CANCELLED}

    # Agent states (running an agent)
    AGENT_STATES = {
        ScanState.RECON,
        ScanState.ATTACK,
        ScanState.EXPLOIT,
        ScanState.REPORT,
    }

    @classmethod
    def is_valid_transition(
        cls,
        from_state: ScanState,
        to_state: ScanState
    ) -> bool:
        """Check if a state transition is valid.

        Args:
            from_state: Current state
            to_state: Desired next state

        Returns:
            True if transition is allowed, False otherwise
        """
        return to_state in cls.VALID_TRANSITIONS.get(from_state, set())

    @classmethod
    def get_next_states(cls, current_state: ScanState) -> Set[ScanState]:
        """Get all valid next states from current state.

        Args:
            current_state: Current workflow state

        Returns:
            Set of valid next states
        """
        return cls.VALID_TRANSITIONS.get(current_state, set())

    @classmethod
    def is_blocking(cls, state: ScanState) -> bool:
        """Check if a state requires external input.

        Args:
            state: State to check

        Returns:
            True if state is blocking (requires user input)
        """
        return state in cls.BLOCKING_STATES

    @classmethod
    def is_terminal(cls, state: ScanState) -> bool:
        """Check if a state is terminal (ends workflow).

        Args:
            state: State to check

        Returns:
            True if state is terminal
        """
        return state in cls.TERMINAL_STATES

    @classmethod
    def is_agent_state(cls, state: ScanState) -> bool:
        """Check if a state represents agent execution.

        Args:
            state: State to check

        Returns:
            True if an agent should be running in this state
        """
        return state in cls.AGENT_STATES

    @classmethod
    def get_agent_for_state(cls, state: ScanState) -> Optional[str]:
        """Get the agent type for a given state.

        Args:
            state: Workflow state

        Returns:
            Agent type string or None if not an agent state
        """
        agent_mapping = {
            ScanState.RECON: "recon",
            ScanState.ATTACK: "attack",
            ScanState.EXPLOIT: "exploit",
            ScanState.REPORT: "report",
        }
        return agent_mapping.get(state)

    @classmethod
    def get_progress_percentage(cls, state: ScanState) -> int:
        """Get approximate progress percentage for a state.

        Args:
            state: Current workflow state

        Returns:
            Progress percentage (0-100)
        """
        progress_mapping = {
            ScanState.INITIALIZING: 0,
            ScanState.QUEUED: 5,
            ScanState.RECON: 20,
            ScanState.ATTACK: 50,
            ScanState.DECISION_GATE: 60,
            ScanState.EXPLOIT: 75,
            ScanState.REPORT: 90,
            ScanState.COMPLETED: 100,
            ScanState.FAILED: 0,
            ScanState.CANCELLED: 0,
            ScanState.PAUSED: 0,  # Keep previous progress
            ScanState.RESUMING: 0,  # Keep previous progress
        }
        return progress_mapping.get(state, 0)

    @classmethod
    def validate_workflow_path(cls, states: List[ScanState]) -> bool:
        """Validate a sequence of states represents a valid workflow.

        Args:
            states: List of states in order

        Returns:
            True if all transitions are valid
        """
        if not states:
            return True

        for i in range(len(states) - 1):
            if not cls.is_valid_transition(states[i], states[i + 1]):
                return False
        return True

    @classmethod
    def get_state_description(cls, state: ScanState) -> str:
        """Get human-readable description of a state.

        Args:
            state: State to describe

        Returns:
            Human-readable description
        """
        descriptions = {
            ScanState.INITIALIZING: "Initializing scan environment",
            ScanState.QUEUED: "Waiting for available resources",
            ScanState.RECON: "Performing reconnaissance and static analysis",
            ScanState.ATTACK: "Detecting vulnerabilities",
            ScanState.DECISION_GATE: "Waiting for user approval to exploit findings",
            ScanState.EXPLOIT: "Generating proof-of-concept exploits",
            ScanState.REPORT: "Generating final security report",
            ScanState.COMPLETED: "Scan completed successfully",
            ScanState.FAILED: "Scan failed with error",
            ScanState.CANCELLED: "Scan cancelled by user",
            ScanState.PAUSED: "Scan paused by user",
            ScanState.RESUMING: "Resuming scan from pause",
        }
        return descriptions.get(state, f"Unknown state: {state}")
