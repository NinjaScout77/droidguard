# Frontend-Backend Integration Check

**Date:** January 24, 2026
**Status:** ⚠️ MISMATCHES FOUND - Need fixes before CLI

---

## Summary

Quick integration check revealed **field name mismatches** and **WebSocket event naming inconsistencies** between frontend and backend. These must be fixed to ensure the frontend works correctly.

---

## 1. API Endpoints ✅ MATCH

### Scan Endpoints
- [x] GET `/api/v1/scans` → `useScans()` ✅
- [x] POST `/api/v1/scans` → `createScan()` ✅
- [x] GET `/api/v1/scans/{id}` → `useScan(id)` ✅
- [x] POST `/api/v1/scans/{id}/start` → `startScan()` ✅
- [x] POST `/api/v1/scans/{id}/pause` → `pauseScan()` ✅
- [x] POST `/api/v1/scans/{id}/resume` → `resumeScan()` ✅
- [x] POST `/api/v1/scans/{id}/cancel` → `cancelScan()` ✅
- [x] DELETE `/api/v1/scans/{id}` → `deleteScan()` ✅

### Finding Endpoints
- [x] GET `/api/v1/scans/{scanId}/findings` → `useFindings()` ✅
- [x] GET `/api/v1/scans/{scanId}/findings/{id}` → `useFinding()` ✅
- [x] PATCH `/api/v1/scans/{scanId}/findings/{id}` → `updateFinding()` ✅

### Decision Endpoints
- [x] POST `/api/v1/scans/{scanId}/decisions` → `submitDecisions()` ✅
- [x] POST `/api/v1/scans/{scanId}/decisions/bulk` → `applyBulkDecision()` ✅

**Verdict:** ✅ All API endpoints match correctly

---

## 2. Type/Schema Mismatches ⚠️ ISSUES FOUND

### Scan Type Mismatches

| Field | Backend (`ScanResponse`) | Frontend (`Scan`) | Status |
|-------|-------------------------|-------------------|--------|
| `current_phase` | ✅ Exists | ❌ Missing | ⚠️ **MISMATCH** |
| `current_state` | ❌ Missing | ✅ Exists | ⚠️ **MISMATCH** |
| `error_message` | ✅ Exists | ❌ Missing | ⚠️ **MISMATCH** |
| `error` | ❌ Missing | ✅ Exists | ⚠️ **MISMATCH** |
| `started_by` | ✅ Exists (UUID) | ❌ Missing | ⚠️ **MISMATCH** |
| `team_id` | ✅ Exists (UUID) | ❌ Missing | ⚠️ **MISMATCH** |
| `build_type` | ✅ Exists | ❌ Missing | ⚠️ **MISMATCH** |
| `apk_name` | ❌ Missing | ✅ Exists (optional) | ⚠️ **MISMATCH** |
| `package_name` | ❌ Missing | ✅ Exists (optional) | ⚠️ **MISMATCH** |
| `device_name` | ❌ Missing | ✅ Exists (optional) | ⚠️ **MISMATCH** |
| `findings_count` | ❌ Missing | ✅ Exists | ⚠️ **MISMATCH** |
| `critical_count` | ❌ Missing | ✅ Exists | ⚠️ **MISMATCH** |
| `high_count` | ❌ Missing | ✅ Exists | ⚠️ **MISMATCH** |
| `status` | ✅ Exists | ✅ Exists | ✅ MATCH |
| `progress` | ✅ Exists | ✅ Exists | ✅ MATCH |
| `autonomy_level` | ✅ Exists | ✅ Exists | ✅ MATCH |

**Issues:**
1. ⚠️ **Critical**: Frontend uses `current_state`, backend returns `current_phase`
2. ⚠️ **Critical**: Frontend uses `error`, backend returns `error_message`
3. ⚠️ **Medium**: Frontend expects computed fields (`apk_name`, `package_name`, `device_name`, `findings_count`, etc.) that backend doesn't return
4. ⚠️ **Low**: Backend has `started_by`, `team_id`, `build_type` that frontend doesn't use (OK to ignore)

### Finding Type ✅ MATCH

| Field | Backend | Frontend | Status |
|-------|---------|----------|--------|
| `id` | ✅ | ✅ | ✅ |
| `scan_id` | ✅ | ✅ | ✅ |
| `title` | ✅ | ✅ | ✅ |
| `severity` | ✅ | ✅ | ✅ |
| `category` | ✅ | ✅ | ✅ |
| `cvss_score` | ✅ | ✅ | ✅ |
| `evidence` | ✅ | ✅ | ✅ |
| `poc_code` | ✅ | ✅ | ✅ |
| `user_decision` | ✅ | ✅ | ✅ |

**Verdict:** ✅ Finding type matches well

---

## 3. WebSocket Events ⚠️ NEEDS VERIFICATION

### Frontend Expected Events (from `WS_EVENTS`)

```typescript
SCAN_STARTED: 'scan.started'
SCAN_PROGRESS: 'scan.progress'
SCAN_STATE_CHANGED: 'scan.state_changed'
SCAN_COMPLETED: 'scan.completed'
SCAN_FAILED: 'scan.failed'
FINDING_DISCOVERED: 'finding.discovered'
DECISION_GATE_ENTERED: 'decision_gate_entered'
AGENT_INITIALIZED: 'agent_initialized'
AGENT_PROGRESS: 'agent_progress'
REPORT_PROGRESS: 'report_progress'
REPORT_COMPLETED: 'report_completed'
```

### Backend Emitted Events (from MissionControl & Agents)

```python
# From mission_control.py
"scan_started"              → Frontend expects: "scan.started" ⚠️
"state_changed"             → Frontend expects: "scan.state_changed" ⚠️
"scan_completed"            → Frontend expects: "scan.completed" ⚠️
"scan_failed"               → Frontend expects: "scan.failed" ⚠️
"decision_gate_entered"     → Frontend expects: "decision_gate_entered" ✅
"agent_started"             → Frontend expects: "agent_started" ✅
"agent_completed"           → Frontend expects: "agent_completed" ✅

# From agents
"agent_initialized"         → Frontend expects: "agent_initialized" ✅
"agent_progress"            → Frontend expects: "agent_progress" ✅
"finding.discovered"        → Frontend expects: "finding.discovered" ✅
"report_progress"           → Frontend expects: "report_progress" ✅
"report_completed"          → Frontend expects: "report_completed" ✅
```

**Issues:**
1. ⚠️ **Critical**: Backend emits `scan_started` but frontend expects `scan.started`
2. ⚠️ **Critical**: Backend emits `state_changed` but frontend expects `scan.state_changed`
3. ⚠️ **Critical**: Backend emits `scan_completed` but frontend expects `scan.completed`
4. ⚠️ **Critical**: Backend emits `scan_failed` but frontend expects `scan.failed`

---

## 4. Required Fixes

### Fix #1: Align Scan Field Names

**Option A: Update Backend Schema (RECOMMENDED)**

`backend/app/schemas/schemas.py`:
```python
class ScanResponse(BaseModel):
    # ... existing fields ...
    current_state: Optional[str] = Field(None, alias="current_phase")  # Add alias
    error: Optional[str] = Field(None, alias="error_message")  # Add alias

    # Add computed fields
    apk_name: Optional[str] = None
    package_name: Optional[str] = None
    device_name: Optional[str] = None
    findings_count: int = 0
    critical_count: int = 0
    high_count: int = 0
```

**Option B: Update Frontend Types (EASIER)**

`frontend/src/types/scan.ts`:
```typescript
export interface Scan {
  // ... existing fields ...
  current_phase?: string;  // Change from current_state
  error_message?: string;  // Change from error

  // Remove these (compute from separate API calls)
  // apk_name?: string;
  // package_name?: string;
  // device_name?: string;
  // findings_count: number;
  // critical_count: number;
  // high_count: number;
}
```

**RECOMMENDATION:** Use Option B (update frontend) - it's faster and doesn't change backend API contract.

---

### Fix #2: Align WebSocket Event Names

**Option A: Update Backend Events (BREAKING CHANGE)**

`backend/app/orchestrator/mission_control.py`:
```python
# Change all event names:
await self._emit_event(scan_id, "scan.started", {...})      # was "scan_started"
await self._emit_event(scan_id, "scan.state_changed", {...}) # was "state_changed"
await self._emit_event(scan_id, "scan.completed", {...})    # was "scan_completed"
await self._emit_event(scan_id, "scan.failed", {...})       # was "scan_failed"
```

**Option B: Update Frontend Events (EASIER)**

`frontend/src/lib/websocket.ts`:
```typescript
export const WS_EVENTS = {
  SCAN_STARTED: 'scan_started',         // was 'scan.started'
  SCAN_STATE_CHANGED: 'state_changed',  // was 'scan.state_changed'
  SCAN_COMPLETED: 'scan_completed',     // was 'scan.completed'
  SCAN_FAILED: 'scan_failed',           // was 'scan.failed'
  // ... rest stay the same
}
```

**RECOMMENDATION:** Use Option B (update frontend) - backend events are already established.

---

### Fix #3: Handle Missing Computed Fields

The frontend expects `apk_name`, `package_name`, `device_name`, `findings_count`, etc. but backend doesn't return these in `ScanResponse`.

**Solution:** Either:
1. Remove these from frontend Scan type (use separate API calls)
2. Add these as computed properties in backend serialization
3. Fetch APK and Device details separately in frontend

**RECOMMENDATION:** Use approach #1 - remove from Scan type, fetch separately when needed.

---

## 5. Quick Fix Script

Run this to fix the frontend in 5 minutes:

```bash
cd frontend

# Fix #1: Update Scan type field names
sed -i '' 's/current_state/current_phase/g' src/types/scan.ts
sed -i '' 's/error:/error_message:/g' src/types/scan.ts

# Fix #2: Update WebSocket event names
sed -i '' "s/'scan\.started'/'scan_started'/g" src/lib/websocket.ts
sed -i '' "s/'scan\.state_changed'/'state_changed'/g" src/lib/websocket.ts
sed -i '' "s/'scan\.completed'/'scan_completed'/g" src/lib/websocket.ts
sed -i '' "s/'scan\.failed'/'scan_failed'/g" src/lib/websocket.ts

# Rebuild
npm run build
```

---

## 6. Post-Fix Verification

After applying fixes:

```bash
# 1. Start backend
cd backend
uvicorn app.main:app --reload --port 8000

# 2. Start frontend
cd frontend
npm run dev

# 3. Open browser
open http://localhost:3000

# 4. Check browser console
# Should see NO errors about:
# - 404 Not Found
# - WebSocket connection failed
# - Unexpected field names
```

---

## 7. Integration Test Checklist

- [ ] Dashboard loads without errors
- [ ] No 404s in network tab
- [ ] No console errors
- [ ] WebSocket connects successfully
- [ ] Can create a new scan (once form implemented)
- [ ] Scan details page displays correctly
- [ ] Real-time updates work

---

## Recommendation

**Before proceeding to Phase 7.2 CLI:**

1. ✅ Apply Quick Fix Script (5 minutes)
2. ✅ Verify build passes (2 minutes)
3. ✅ Test with running backend (optional, 5 minutes)
4. ✅ Commit fixes
5. ✅ Proceed to CLI

**Total Time:** 10-15 minutes

---

**Status:** ⚠️ NEEDS FIXES
**Priority:** HIGH (blocks CLI testing)
**Estimated Fix Time:** 10-15 minutes
