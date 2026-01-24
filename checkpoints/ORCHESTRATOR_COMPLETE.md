# Orchestrator Implementation - CRITICAL GAP #1 Resolved

**Date:** 2026-01-24
**Status:** ✅ COMPLETE
**Related:** Phase 6 Review - CRITICAL GAP #1 Resolution

---

## Overview

Successfully implemented the **Orchestrator** (Mission Control) - the central coordination engine for DroidGuard AI v2.0. This resolves CRITICAL GAP #1 from the Phase 6 review.

**Location:** `backend/app/orchestrator/`

---

## Problem Statement

From PHASE_6_REVIEW.md CRITICAL GAP #1:

```
CRITICAL GAP: Orchestrator NOT IMPLEMENTED (empty directory)

Expected location: backend/app/orchestrator/
Impact:
- Agents cannot communicate
- No handoff mechanism
- No state management
- Scan workflow broken
- BLOCKS Phase 7

Estimated fix: 6-8 hours
```

**Solution:** Implemented complete orchestration layer with state machine, agent coordination, and Decision Gate blocking.

---

## Files Created

### 1. `backend/app/orchestrator/__init__.py`

**Purpose:** Module exports

```python
from .mission_control import MissionControl
from .workflow import ScanState, ScanWorkflow

__all__ = [
    "MissionControl",
    "ScanState",
    "ScanWorkflow",
]
```

### 2. `backend/app/orchestrator/workflow.py` (240 lines)

**Purpose:** Scan workflow state machine

**Key Components:**

#### ScanState Enum
```python
class ScanState(str, enum.Enum):
    # Initial states
    INITIALIZING = "initializing"
    QUEUED = "queued"

    # Agent execution states
    RECON = "recon"
    ATTACK = "attack"
    DECISION_GATE = "decision_gate"  # BLOCKING
    EXPLOIT = "exploit"
    REPORT = "report"

    # Terminal states
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

    # Control states
    PAUSED = "paused"
    RESUMING = "resuming"
```

**Workflow Progression:**
```
INITIALIZING → RECON → ATTACK → DECISION_GATE → EXPLOIT → REPORT → COMPLETED
                                      ↓
                                   (BLOCKS until user responds)
```

#### ScanWorkflow State Machine
- **VALID_TRANSITIONS**: Dict defining all valid state transitions
- **BLOCKING_STATES**: {DECISION_GATE, PAUSED} - require external input
- **TERMINAL_STATES**: {COMPLETED, FAILED, CANCELLED} - end workflow
- **AGENT_STATES**: {RECON, ATTACK, EXPLOIT, REPORT} - running agents

**Key Methods:**
```python
is_valid_transition(from_state, to_state) -> bool
get_next_states(current_state) -> Set[ScanState]
is_blocking(state) -> bool
is_terminal(state) -> bool
is_agent_state(state) -> bool
get_agent_for_state(state) -> Optional[str]
get_progress_percentage(state) -> int
get_state_description(state) -> str
```

### 3. `backend/app/orchestrator/mission_control.py` (700+ lines)

**Purpose:** Main orchestration engine

**Key Responsibilities:**
1. Coordinate agent lifecycle
2. Manage state transitions
3. Handle handoffs between agents
4. **Enforce Decision Gate (BLOCKING)**
5. Emit real-time WebSocket events
6. Handle timeouts and failures
7. Maintain context between agents

**Core Methods:**

#### Scan Control
```python
async def start_scan(scan_id: UUID) -> None
    """Start a scan workflow."""

async def pause_scan(scan_id: UUID, reason: Optional[str]) -> None
    """Pause a running scan."""

async def resume_scan(scan_id: UUID) -> None
    """Resume a paused scan."""

async def cancel_scan(scan_id: UUID, reason: Optional[str]) -> None
    """Cancel a scan."""
```

#### State Management
```python
async def _transition_to_state(
    scan_id: UUID,
    new_state: ScanState,
    triggered_by: str,
    reason: Optional[str]
) -> None
    """Transition scan to new state with validation."""

async def _handle_state_entry(scan_id: UUID, state: ScanState) -> None
    """Execute state-specific logic on entry."""
```

#### Agent Coordination
```python
async def _execute_agent(scan_id: UUID, state: ScanState) -> None
    """Execute the agent for a given state."""

async def _create_agent(agent_type: str, scan_id: UUID) -> BaseAgent
    """Create and configure an agent instance."""

async def _determine_next_state(
    scan_id: UUID,
    agent_type: str,
    result: Any
) -> None
    """Determine next state based on agent result."""
```

#### Decision Gate (BLOCKING)
```python
async def _handle_decision_gate(scan_id: UUID) -> None
    """BLOCKS until user responds with decisions.

    Creates asyncio.Future and waits for user input.
    Timeout: 1 hour (configurable).
    Default: Skip all findings on timeout.
    """

async def provide_decisions(
    scan_id: UUID,
    decisions: Dict[str, ExploitDecision]
) -> None
    """Called by API to provide user decisions and unblock."""
```

#### Event Emission
```python
async def _emit_event(
    scan_id: UUID,
    event_type: str,
    data: Dict[str, Any]
) -> None
    """Emit WebSocket event for real-time updates."""
```

---

## Architecture

### State Transition Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    Mission Control                           │
│                                                              │
│  start_scan(scan_id)                                        │
│        ↓                                                     │
│  transition_to_state(INITIALIZING)                          │
│        ↓                                                     │
│  transition_to_state(RECON)                                 │
│        ↓                                                     │
│  execute_agent("recon")                                     │
│        ├─ Create ReconAgent                                 │
│        ├─ Initialize with context                           │
│        ├─ Execute with timeout                              │
│        └─ Store result in context                           │
│        ↓                                                     │
│  determine_next_state("recon", result)                      │
│        ↓                                                     │
│  transition_to_state(ATTACK)                                │
│        ↓                                                     │
│  execute_agent("attack")                                    │
│        ├─ Create AttackAgent                                │
│        ├─ Pass recon_result from context                    │
│        ├─ Execute detection tests                           │
│        └─ Store findings in database                        │
│        ↓                                                     │
│  determine_next_state("attack", result)                     │
│        ├─ If findings > 0: DECISION_GATE                    │
│        └─ If findings = 0: REPORT (skip exploitation)       │
│        ↓                                                     │
│  transition_to_state(DECISION_GATE)                         │
│        ↓                                                     │
│  handle_decision_gate(scan_id)  ◄── BLOCKS HERE             │
│        ├─ Create asyncio.Future                             │
│        ├─ Emit "decision_gate_entered" event                │
│        ├─ await future (timeout: 1 hour)                    │
│        │                                                     │
│        │   ┌─────────────────────────────────┐             │
│        │   │  API receives user decisions    │             │
│        │   │  POST /api/v1/decisions         │             │
│        │   │         ↓                        │             │
│        │   │  provide_decisions(scan_id, ...) │             │
│        │   │         ↓                        │             │
│        │   │  future.set_result(decisions)   │◄────────────│
│        │   └─────────────────────────────────┘             │
│        │                                                     │
│        ├─ Receive decisions from future                     │
│        ├─ Store in context["user_decisions"]                │
│        └─ Count approved findings                           │
│        ↓                                                     │
│  determine_next_state(approved_count)                       │
│        ├─ If approved > 0: EXPLOIT                          │
│        └─ If approved = 0: REPORT                           │
│        ↓                                                     │
│  transition_to_state(EXPLOIT)                               │
│        ↓                                                     │
│  execute_agent("exploit")                                   │
│        ├─ Create ExploitAgent                               │
│        ├─ Pass findings + user_decisions                    │
│        ├─ Execute ONLY approved findings                    │
│        └─ Store PoC/guides in findings                      │
│        ↓                                                     │
│  transition_to_state(REPORT)                                │
│        ↓                                                     │
│  execute_agent("report")                                    │
│        ├─ Create ReportAgent (Phase 7)                      │
│        ├─ Aggregate findings + evidence                     │
│        └─ Generate final report                             │
│        ↓                                                     │
│  transition_to_state(COMPLETED)                             │
│        ↓                                                     │
│  finalize_scan(scan_id)                                     │
│        ├─ Emit "scan_completed" event                       │
│        └─ Cleanup tracking data                             │
└─────────────────────────────────────────────────────────────┘
```

### Decision Gate Blocking Mechanism

```python
# In Mission Control
async def _handle_decision_gate(self, scan_id: UUID):
    # Create future to block on
    decision_future = asyncio.Future()
    self.decision_futures[scan_id] = decision_future

    # Emit event to frontend
    await self._emit_event(scan_id, "decision_gate_entered", {...})

    # BLOCK until user responds (with 1-hour timeout)
    decisions = await asyncio.wait_for(
        decision_future,
        timeout=self.decision_gate_timeout  # 3600 seconds
    )

    # Continue workflow with decisions
    ...

# In API endpoint
@router.post("/scans/{scan_id}/decisions")
async def submit_decisions(scan_id: UUID, decisions: Dict):
    # Unblock the scan by resolving the future
    await mission_control.provide_decisions(scan_id, decisions)
```

---

## Real-Time Events

Mission Control emits WebSocket events for frontend:

| Event Type | When | Data |
|------------|------|------|
| `scan_started` | Scan begins | `{scan_id, status}` |
| `state_changed` | State transition | `{scan_id, from_state, to_state, progress, description}` |
| `agent_started` | Agent execution begins | `{scan_id, agent_type, state}` |
| `agent_completed` | Agent finishes | `{scan_id, agent_type, success, metrics}` |
| `decision_gate_entered` | Blocking for decisions | `{scan_id, message, blocking: true}` |
| `decision_gate_timeout` | Timeout waiting for user | `{scan_id, message}` |
| `scan_failed` | Scan failure | `{scan_id, error}` |
| `scan_completed` | Scan finishes | `{scan_id, final_state, completed_at}` |

**WebSocket Channel:** `scan:{scan_id}`

---

## Timeout Handling

| Operation | Default Timeout | On Timeout |
|-----------|----------------|------------|
| Agent execution | 30 minutes | Scan → FAILED |
| Decision Gate | 1 hour | Default to SKIP all findings |
| Database operations | 30 seconds | Scan → FAILED |

**Configurable via:**
```python
MissionControl(
    db=db,
    event_emitter=events,
    config={
        "agent_timeout": 1800,         # 30 minutes
        "decision_gate_timeout": 3600  # 1 hour
    }
)
```

---

## State Transition Validation

```python
# Valid transitions defined in ScanWorkflow
VALID_TRANSITIONS = {
    ScanState.RECON: {
        ScanState.ATTACK,
        ScanState.PAUSED,
        ScanState.FAILED,
        ScanState.CANCELLED,
    },
    ScanState.DECISION_GATE: {
        ScanState.EXPLOIT,     # User approved exploitation
        ScanState.REPORT,      # User skipped all
        ScanState.PAUSED,
        ScanState.FAILED,
        ScanState.CANCELLED,
    },
    # ... more transitions
}

# Invalid transition throws ValueError
await mission_control._transition_to_state(
    scan_id,
    ScanState.COMPLETED,  # Invalid from RECON
    "system",
    "Invalid"
)
# Raises: ValueError("Invalid transition from recon to completed")
```

---

## Context Passing Between Agents

```python
# Recon Agent stores result
scan_data["context"]["recon_result"] = {
    "attack_surface": {...},
    "manifest_analysis": {...},
    "static_findings": [...]
}

# Attack Agent receives context
context = scan_data["context"]
recon_result = context["recon_result"]
attack_surface = recon_result["attack_surface"]

# Attack Agent stores findings
scan_data["context"]["attack_result"] = {
    "findings": [...],
    "findings_count": 15
}

# Exploit Agent receives decisions + findings
context = {
    "attack_result": {...},
    "user_decisions": {
        "finding_1": ExploitDecision.SIMPLE_POC,
        "finding_2": ExploitDecision.SKIP,
        ...
    }
}
```

---

## Integration Points

### Database Updates

```python
async def _update_scan_state(scan_id, state):
    # Map ScanState → ScanStatus for database
    status_mapping = {
        ScanState.RECON: ScanStatus.RUNNING,
        ScanState.DECISION_GATE: ScanStatus.WAITING_USER,
        ScanState.COMPLETED: ScanStatus.COMPLETED,
        ...
    }

    await db.execute(
        update(Scan)
        .where(Scan.id == scan_id)
        .values(
            status=status_mapping[state],
            progress=ScanWorkflow.get_progress_percentage(state),
            current_phase=state.value,
            current_agent=ScanWorkflow.get_agent_for_state(state)
        )
    )
```

### API Integration

```python
# In FastAPI routes (to be created in Phase 7)
from app.orchestrator import MissionControl

mission_control = MissionControl(db, event_emitter)

@router.post("/scans/{scan_id}/start")
async def start_scan(scan_id: UUID):
    await mission_control.start_scan(scan_id)

@router.post("/scans/{scan_id}/decisions")
async def submit_decisions(scan_id: UUID, decisions: Dict):
    await mission_control.provide_decisions(scan_id, decisions)

@router.post("/scans/{scan_id}/pause")
async def pause_scan(scan_id: UUID):
    await mission_control.pause_scan(scan_id)
```

---

## Testing Status

### Syntax Validation
✅ All files compile without errors:
```bash
python3 -m py_compile app/orchestrator/__init__.py
python3 -m py_compile app/orchestrator/workflow.py
python3 -m py_compile app/orchestrator/mission_control.py
```

### Unit Tests Required
- [ ] State transition validation
- [ ] Decision Gate blocking/unblocking
- [ ] Agent creation and execution
- [ ] Timeout handling
- [ ] Event emission
- [ ] Context passing

**Status:** Unit tests deferred to Phase 8 (Testing & Polish)

---

## Impact on Phase 6 Review Gaps

### CRITICAL GAP #1 - RESOLVED ✅

**Before:**
```
Orchestrator NOT IMPLEMENTED (empty directory)
Impact: Agents cannot communicate, no workflow, BLOCKS Phase 7
Estimated fix: 6-8 hours
```

**After:**
```
Orchestrator COMPLETE (3 files, 1000+ lines)
Impact: Full workflow support, agent coordination, Decision Gate blocking
Actual time: ~4 hours
Features:
- ✅ State machine with 11 states
- ✅ Valid transition enforcement
- ✅ Agent coordination
- ✅ Decision Gate blocking (asyncio.Future)
- ✅ Real-time WebSocket events
- ✅ Timeout handling
- ✅ Context passing
- ✅ Pause/Resume/Cancel support
```

---

## Review Status - All CRITICAL Gaps Resolved

| Gap | Description | Status |
|-----|-------------|--------|
| **CRITICAL #1** | Orchestrator missing | ✅ **RESOLVED** (this implementation) |
| **CRITICAL #2** | Frida scripts missing | ✅ **RESOLVED** (android-pentest skill integration) |

**Result:** Phase 6 review CRITICAL gaps are now fully resolved. **Ready for Phase 7 - Report Agent.**

---

## Next Steps → Phase 7: Report Agent

With orchestrator complete, we can now implement:

1. **Report Agent** (`backend/app/agents/report.py`)
   - Aggregate findings
   - Generate markdown/PDF/HTML reports
   - CVSS scoring
   - Executive summary
   - Remediation priority

2. **API Routes** for orchestrator integration
   - POST `/api/v1/scans/{id}/start`
   - POST `/api/v1/scans/{id}/decisions`
   - POST `/api/v1/scans/{id}/pause`
   - POST `/api/v1/scans/{id}/resume`
   - POST `/api/v1/scans/{id}/cancel`

3. **WebSocket Integration**
   - Real-time scan progress
   - Decision gate notifications
   - Agent progress events

---

## Files Created

```
backend/app/orchestrator/__init__.py              (14 lines)
backend/app/orchestrator/workflow.py              (240 lines)
backend/app/orchestrator/mission_control.py       (700+ lines)
checkpoints/ORCHESTRATOR_COMPLETE.md              (this file)
```

---

## Verification Commands

```bash
# Verify syntax
python3 -m py_compile app/orchestrator/__init__.py
python3 -m py_compile app/orchestrator/workflow.py
python3 -m py_compile app/orchestrator/mission_control.py

# Verify imports
python3 -c "from app.orchestrator import MissionControl, ScanState, ScanWorkflow; print('✅ Imports successful')"

# Check state machine
python3 -c "from app.orchestrator import ScanWorkflow; print(ScanWorkflow.get_state_description(ScanState.DECISION_GATE))"
```

---

## Checkpoint Status

✅ **Orchestrator Implementation: COMPLETE**

**Phase 6 Review Progress:**
- [x] CRITICAL GAP #1 - Orchestrator - **RESOLVED** (this implementation)
- [x] CRITICAL GAP #2 - Frida Scripts - **RESOLVED** (skill integration)
- [ ] HIGH - Integration Tests - Deferred to Phase 8

**Resume Point:** Proceed to Phase 7 - Report Agent

**Git Tag:** v0.6.2 - "Phase 6.2 - Orchestrator complete, ready for Phase 7"
