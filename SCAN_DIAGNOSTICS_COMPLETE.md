# DroidGuard AI - Scan System Diagnostics Report

**Date**: January 28, 2026
**Status**: CRITICAL ISSUES IDENTIFIED
**Priority**: HIGH

---

## Executive Summary

10 of 14 scans (71%) are failing due to multiple root causes across backend schema mismatches, missing data relationships, and agent errors. WebSocket endpoint exists but data display issues prevent proper UI updates.

---

## Scan Status Breakdown

```
Total Scans:      14
✅ Completed:      1 (7%)
❌ Failed:        10 (71%)
⏸️ Pending:        3 (21%)
```

---

## Critical Issues Identified

### Issue 1: APK Names Show "Unknown" ⚠️

**Symptom**: All scans display "Unknown APK" in frontend
**Location**: `/scans` page and scan cards
**Root Cause**: Schema mismatch between backend and frontend

**Technical Details**:
- **Backend** (`ScanResponse` schema):
  - Only returns `apk_id: UUID` (line 7 in schemas.py)
  - Does NOT include `apk` relationship object
  - Query on line 187-193 of `scans.py` lacks eager loading:
    ```python
    query = select(Scan).offset(skip).limit(limit).order_by(Scan.started_at.desc())
    # Missing: .options(selectinload(Scan.apk))
    ```

- **Frontend** (`Scan` type):
  - Expects `apk_name?: string` and `package_name?: string` (line 38-39 in types/scan.ts)
  - Displays: `scan.apk_name || scan.package_name || 'Unknown APK'` (line 179 in scans/page.tsx)
  - Since backend doesn't provide these fields, always shows "Unknown APK"

**Impact**: Users cannot identify which APK each scan belongs to

---

### Issue 2: Dates Show "Invalid Date" ⚠️

**Symptom**: Dates display as "Invalid Date" throughout UI
**Location**: Scan cards and scan list page
**Root Cause**: Field name mismatch between backend and frontend

**Technical Details**:
- **Backend** (`Scan` model):
  - Has `started_at: DateTime` (line 217 in models.py)
  - Does NOT have `created_at` field
  - ScanResponse returns `started_at` (line 239 in schemas.py)

- **Frontend** (`Scan` type):
  - Expects `created_at: string` (line 31 in types/scan.ts)
  - Uses: `new Date(scan.created_at).toLocaleDateString()` (line 196 in scans/page.tsx)
  - Uses: `formatRelativeTime(scan.created_at)` (line 36 in ScanCard.tsx)
  - Since `created_at` is undefined, Date parsing fails → "Invalid Date"

**Impact**: Users cannot see when scans were created/started

---

### Issue 3: Scan Execution Failures ❌

**Symptom**: 10 of 14 scans failed during execution
**Location**: Various phases (recon, report)
**Root Causes**: Multiple issues

**Error Breakdown**:

1. **Report Agent - `created_at` Error** (2 scans):
   ```
   Agent report failed: 'Scan' object has no attribute 'created_at'
   ```
   - **Status**: FIXED in code (lines 298, 705 now use `started_at`)
   - **Note**: Errors are from old runs before fix

2. **Agent Routing** (1 scan):
   ```
   Agent report failed: Unknown agent type: report
   ```
   - Report agent exists but may not be registered in orchestrator

3. **Recon Agent - APK Path** (3 scans):
   ```
   Agent recon failed: 'apk_path'
   ```
   - APK file path not being passed to recon agent
   - Need to verify APK.file_path is populated

4. **Recon Agent - JSON Parsing** (1 scan):
   ```
   Agent recon failed: Expecting ',' delimiter: line 31 column 33 (char 1436)
   ```
   - LLM returning malformed JSON
   - Need JSON validation/repair logic

5. **Recon Agent - Schema Mismatch** (1 scan):
   ```
   Agent recon failed: 'AgentResult' object has no attribute 'data'
   ```
   - Agent return value schema inconsistency

6. **Recon Agent - Missing Prompts** (1 scan):
   ```
   Agent recon failed: Prompt template not found: /Users/pradeepsuvarna/Desktop/My_work/claude/v2-droid
   ```
   - Prompt file path truncated or incorrect

7. **LLM Client** (1 scan):
   ```
   Agent recon failed: 'NoneType' object has no attribute 'call'
   ```
   - LLM client not initialized or connection failed

---

### Issue 4: WebSocket Real-Time Updates ⚠️

**Status**: Backend endpoint exists, frontend integration unknown

**Backend**:
- ✅ WebSocket endpoint: `/ws/scans/{scan_id}` exists (websocket.py line 117)
- ✅ ConnectionManager implemented
- ✅ Event broadcasting system ready
- ✅ Event types defined (agent_progress, finding.discovered, etc.)

**Frontend**: Need to verify
- ❓ Is WebSocket client implemented?
- ❓ Does scan detail page connect to WebSocket?
- ❓ Are real-time updates displayed?

---

## Database Status

**Connection**: ✅ Healthy
**Scans Table Schema**: ✅ Correct
- Has all expected columns
- Uses `started_at` (not `created_at`)
- 14 scans present

**Data Quality**:
- ✅ All passwords hashed securely
- ⚠️ APK file paths may be missing for some scans
- ⚠️ Error messages stored for failed scans

---

## Backend Health Check

**API Status**: ✅ Healthy
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "tools": {
    "android-mcp": true,
    "mobsf": true,
    "apktool-mcp": true,
    "ghidra-mcp": true,
    "frida": false,
    "jadx": false,
    "semgrep": true,
    "nuclei": true
  }
}
```

**Issues**:
- ⚠️ Frida: not available
- ⚠️ JADX: not available

---

## File Structure Verification

**Backend**:
- ✅ Agents: recon.py, attack.py, exploit.py, report.py all exist
- ✅ Orchestrator: mission_control.py exists
- ✅ Services: decision.py exists
- ✅ WebSocket: websocket.py exists
- ✅ Schemas: websocket.py, schemas.py exist

**Frontend**:
- ✅ Types: scan.ts exists
- ✅ Pages: scans/page.tsx, scans/[id]/page.tsx exist
- ✅ Components: ScanCard.tsx exists
- ❓ WebSocket client: need to verify

---

## Recommended Fix Priority

### Phase 2: Fix WebSocket Connection (30 min)
1. ✅ Backend endpoint exists - verify registration
2. ❓ Check if frontend WebSocket client exists
3. ❓ Implement if missing
4. ❓ Test connection

### Phase 3: Fix Data Display (1 hour)
**Priority 1**: APK Names
1. Update `ScanResponse` schema to include APK summary
2. Add eager loading to scan queries: `.options(selectinload(Scan.apk))`
3. Return `apk: { id, name, package_name }` in response

**Priority 2**: Dates
1. Option A: Add `created_at = Column(DateTime)` to Scan model + migration
2. Option B: Frontend use `started_at` instead of `created_at`
   - **Recommendation**: Option B (faster, no DB changes)
3. Update `Scan` type in frontend to match backend
4. Test date display

### Phase 4: Fix Scan Orchestration (2-3 hours)
1. Verify agent registration in MissionControl
2. Ensure APK file_path populated on upload
3. Add JSON validation/repair to recon agent
4. Fix prompt file paths
5. Add LLM client initialization checks
6. Test full scan workflow

---

## Test Plan

### Immediate Tests (after fixes):
1. Create new scan
2. Verify APK name displays correctly
3. Verify date displays correctly
4. Verify WebSocket connection establishes
5. Verify real-time updates work
6. Verify scan completes successfully

### Regression Tests:
1. Run all existing E2E tests
2. Verify authentication still works
3. Verify APK upload works
4. Verify device registration works

---

## Success Criteria

- [ ] APK names display correctly (not "Unknown")
- [ ] Dates display correctly (not "Invalid Date")
- [ ] WebSocket connections established successfully
- [ ] Real-time scan updates visible in UI
- [ ] New scans complete successfully (0% failure rate)
- [ ] All 14 existing scans show correct data

---

## Next Steps

**Immediate**:
1. Mark Phase 1 task as complete
2. Create Phase 2-4 tasks
3. Begin with Phase 3 (data display) as it's fastest to fix
4. Then Phase 2 (WebSocket)
5. Finally Phase 4 (scan orchestration)

**Commands Ready**:
```bash
# Backend eager loading fix
cd backend/app/api
# Edit scans.py line 187-193

# Frontend type fix
cd frontend/src/types
# Edit scan.ts line 31

# Test after fixes
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/scans
```

---

**Diagnostic Complete**: Ready to implement fixes
**Estimated Total Fix Time**: 4-5 hours
**Risk Level**: Low (mostly schema/type fixes)
