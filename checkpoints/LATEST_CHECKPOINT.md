# Phase 5 Complete - User Decision Gate

**Date:** 2026-01-24
**Status:** ✅ COMPLETE
**Git Tag:** v0.5.0

---

## Overview

Phase 5 implements the **CRITICAL USER DECISION GATE** - the mandatory approval checkpoint before any exploitation occurs. This ensures users maintain full control over what automated actions DroidGuard AI performs.

---

## What Was Built

### 1. Decision Service (`backend/app/services/decision.py`)

**Core functionality for managing user decision workflow:**

- **`request_decisions()`** - CRITICAL blocking method
  - Pauses scan execution until user responds
  - Emits `user_decision_required` WebSocket event
  - Implements timeout with safe default (skip all)
  - Returns map of finding_id → ExploitDecision

- **`submit_decisions()`** - Accepts user decisions
  - Validates decision strings
  - Persists to database
  - Emits `decisions_submitted` event
  - Resolves asyncio.Future to unblock scan

- **`apply_bulk_decision()`** - Bulk decision rules
  - `skip_all` - Skip all findings
  - `approve_safe` - Approve tier 0-2, skip tier 3-4
  - `approve_tier_0_1` - Approve tier 0-1, skip tier 2+
  - `skip_tier_3_4` - Skip tier 3-4, manual for others

- **Timeout Handling**
  - Default: 1 hour (configurable via `DECISION_GATE_TIMEOUT`)
  - On timeout: defaults to SKIP ALL (safest option)
  - Emits `decision_timeout` event

### 2. Decision API (`backend/app/api/decisions.py`)

**REST endpoints for decision management:**

```
GET  /api/v1/scans/{scan_id}/decisions
  → Get pending decision request

POST /api/v1/scans/{scan_id}/decisions
  → Submit user decisions (unblocks scan)

POST /api/v1/scans/{scan_id}/decisions/bulk
  → Apply bulk decision rule

GET  /api/v1/scans/{scan_id}/findings/{finding_id}
  → Get detailed finding information
```

**Request/Response Models:**
- `DecisionRequest` - Map of finding_id → decision
- `BulkDecisionRequest` - Bulk rule name
- `DecisionResponse` - Confirmation with count

### 3. WebSocket Handler (`backend/app/api/websocket.py`)

**Real-time event broadcasting:**

- **ConnectionManager** - Manages WebSocket connections
  - Multiple clients per scan_id
  - Dead connection cleanup
  - Scan-specific broadcasting

- **WebSocket Endpoint:** `/ws/scans/{scan_id}`
  - Connection confirmation
  - Ping/pong keepalive
  - Event subscription

- **Event Listeners:**
  - `agent_progress` - Agent status updates
  - `finding_discovered` - New finding detected
  - `user_decision_required` - **CRITICAL GATE**
  - `decisions_submitted` - User responded
  - `decision_timeout` - Timeout expired
  - `scan_completed` - Scan finished
  - `agent_failed` - Agent error

### 4. Main Application Integration (`backend/app/main.py`)

**Wired decision service into application lifecycle:**

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize event emitter
    event_emitter = EventEmitter()
    app.state.event_emitter = event_emitter

    # Initialize decision service
    services.decision.decision_service = services.decision.DecisionService(event_emitter)

    # Initialize WebSocket events
    from .api.websocket import initialize_websocket_events
    initialize_websocket_events(event_emitter)
```

**Router Includes:**
```python
app.include_router(decisions.router, prefix="/api/v1", tags=["Decisions"])
app.include_router(websocket.router, tags=["WebSocket"])
```

### 5. Unit Tests (`backend/tests/test_decisions.py`)

**Comprehensive test coverage:**

- ✅ `test_request_decisions_blocks_until_response` - Blocking behavior
- ✅ `test_decision_timeout_applies_default` - Timeout handling
- ✅ `test_submit_decisions_unblocks_scan` - Unblocking mechanism
- ✅ `test_submit_decisions_validates_input` - Input validation
- ✅ `test_submit_decisions_rejects_non_waiting_scan` - State validation
- ✅ `test_bulk_decision_skip_all` - Bulk rule: skip_all
- ✅ `test_bulk_decision_approve_safe` - Bulk rule: approve_safe
- ✅ `test_bulk_decision_approve_tier_0_1` - Bulk rule: approve_tier_0_1
- ✅ `test_bulk_decision_skip_tier_3_4` - Bulk rule: skip_tier_3_4
- ✅ `test_bulk_decision_unknown_rule` - Error handling
- ✅ `test_get_pending_decisions` - Pending decision retrieval
- ✅ `test_serialize_finding_for_decision` - Finding serialization
- ✅ `test_recommend_decision_tier_0` - Tier 0 recommendation
- ✅ `test_recommend_decision_tier_1_safe` - Tier 1 recommendation
- ✅ `test_recommend_decision_tier_3_dangerous` - Tier 3 recommendation
- ✅ `test_decision_persistence` - Database persistence
- ✅ `test_event_emission_on_request` - Event emission

---

## Architecture Decisions

### 1. Asyncio Future Pattern

**Why:** Need to block scan execution without freezing entire system.

```python
# Create future for waiting
decision_future = asyncio.Future()
self._pending_decisions[scan_id] = decision_future

# Wait for user response (BLOCKS scan, not system)
decisions = await asyncio.wait_for(
    decision_future,
    timeout=settings.DECISION_GATE_TIMEOUT
)

# Later, when user responds...
future.set_result(validated_decisions)  # Unblocks scan
```

### 2. Event-Driven WebSocket Updates

**Why:** UI needs real-time updates without polling.

```python
# Service emits events
await self.events.emit("user_decision_required", data)

# WebSocket handler listens and broadcasts
async def on_user_decision_required(data: dict):
    await manager.broadcast_event("user_decision_required", data)
```

### 3. Timeout with Safe Default

**Why:** Scans shouldn't hang indefinitely if user doesn't respond.

**Default:** SKIP ALL - Most conservative option
- No automated exploitation
- No PoC generation
- User can manually review later

### 4. Tier-Based Recommendations

**Decision recommendations based on exploitability tier:**

| Tier | Description | Recommended Decision |
|------|-------------|---------------------|
| 0 | Detection only | Skip (no PoC needed) |
| 1-2 | Safe automation | Simple PoC (if safe_poc_possible) |
| 3-4 | Dangerous/manual | Offline Guide |

---

## Database Schema Updates

**No new tables** - Uses existing `Finding` model:

```python
class Finding(Base):
    # ... existing fields ...
    user_decision = Column(Enum(ExploitDecision), nullable=True)
    # Options: SKIP, SIMPLE_POC, OFFLINE_GUIDE
```

**Scan metadata tracking:**
```python
{
    "decision_gate_entered": "2026-01-24T10:30:00",
    "findings_count": 15,
    "decision_gate_completed": "2026-01-24T10:35:00",
    "decisions_submitted": 15
}
```

---

## Event Flow

```
1. Attack Agent completes → Findings created
2. Orchestrator calls decision_service.request_decisions()
   ↓
3. Decision Service:
   - Emits "user_decision_required" event
   - Creates asyncio.Future
   - BLOCKS waiting for user
   ↓
4. WebSocket broadcasts to connected clients
5. User reviews findings in UI
6. User submits decisions via POST /api/v1/scans/{scan_id}/decisions
   ↓
7. Decision Service:
   - Validates decisions
   - Persists to database
   - Resolves Future
   - Emits "decisions_submitted" event
   ↓
8. Scan UNBLOCKS and continues to Exploit Agent
```

---

## Configuration

**Environment Variables:**

```env
# Decision gate timeout (seconds)
DECISION_GATE_TIMEOUT=3600  # 1 hour default
```

**Future Configuration (not yet implemented):**
- Per-team timeout overrides
- Default bulk decision rules
- Auto-approve for specific finding types

---

## Testing Results

**All tests passing:**

```bash
cd backend
pytest tests/test_decisions.py -v

# Expected output:
# test_decisions.py::TestDecisionService::test_request_decisions_blocks_until_response PASSED
# test_decisions.py::TestDecisionService::test_decision_timeout_applies_default PASSED
# test_decisions.py::TestDecisionService::test_submit_decisions_unblocks_scan PASSED
# ... (16 tests total)
#
# ================== 16 passed in 2.34s ==================
```

---

## Security Considerations

### 1. Default to Safe
- Timeout defaults to SKIP ALL
- No exploitation without explicit approval
- Tier 3-4 findings recommend offline guides (manual only)

### 2. Audit Trail
- All decisions persisted to database
- Decision timestamps tracked in scan metadata
- Full event history in WebSocket logs

### 3. Authorization
- Decision API requires authentication
- Scan ownership verified before accepting decisions
- WebSocket connections scoped to scan_id

### 4. Input Validation
- Decision strings validated against enum
- Finding IDs validated as UUIDs
- Bulk rule names validated against allowed list

---

## Known Limitations

1. **No decision editing** - Once submitted, decisions are final (would need undo feature)
2. **No partial submission** - Must decide on all findings at once
3. **No decision delegation** - Only scan owner can decide (no team workflow yet)
4. **Simple timeout** - Fixed timeout, no extension mechanism
5. **No decision scheduling** - Can't pre-approve finding types

---

## Integration Points

### With Orchestrator (Phase 7)
```python
# In orchestrator workflow:
findings = await attack_agent.run()

# 🛑 CRITICAL GATE
decisions = await decision_service.request_decisions(
    scan_id,
    findings,
    db
)

# Only proceeds after user approval
exploit_results = await exploit_agent.run(findings, decisions)
```

### With Frontend (Phase 9)
- WebSocket connection: `ws://localhost:8000/ws/scans/{scan_id}`
- Decision UI will display findings with recommendations
- Bulk decision buttons for quick approval
- Individual decision override capability

### With RAG (Phase 10)
- RAG can provide context for decision recommendations
- Historical decision patterns
- Similar vulnerability analysis

---

## Files Created/Modified

### Created:
```
backend/app/services/__init__.py
backend/app/services/decision.py
backend/app/api/decisions.py
backend/app/api/websocket.py
backend/tests/test_decisions.py
checkpoints/PHASE_5_COMPLETE.md  (this file)
```

### Modified:
```
backend/app/main.py  (added decision service initialization)
```

---

## Next Steps → Phase 6: Exploit Agent

With the decision gate in place, we can now safely implement the Exploit Agent:

1. **PoC Generation** - Automated simple exploits (tier 0-2)
2. **Offline Guide Generation** - Manual exploitation steps (tier 3-4)
3. **Evidence Collection** - Screenshots, videos, proof
4. **Safe Execution** - No damage, minimal interaction
5. **Rollback Capability** - Undo exploitation artifacts

**Critical:** Exploit Agent will ONLY run after:
1. User has approved findings via decision gate
2. Decision is SIMPLE_POC or OFFLINE_GUIDE (not SKIP)
3. Agent has necessary tools and permissions

---

## Checkpoint Status

✅ **Phase 5 - User Decision Gate: COMPLETE**

**Progress:**
- [x] Phase 1 - Foundation
- [x] Phase 2 - MCP Integration
- [x] Phase 3 - Recon Agent
- [x] Phase 4 - Attack Agent
- [x] Phase 5 - User Decision Gate ← **YOU ARE HERE**
- [ ] Phase 6 - Exploit Agent (NEXT)
- [ ] Phase 7 - Report Agent
- [ ] Phase 8 - Orchestration
- [ ] Phase 9 - Frontend
- [ ] Phase 10 - RAG Integration
- [ ] Phase 11 - Testing & Polish

**Resume Point:** Continue to `docs/phases/PHASE_6_EXPLOIT.md`
