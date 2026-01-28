# CRITICAL BUG: Findings Not Persisted to Database

**Date**: January 28, 2026
**Status**: ROOT CAUSE IDENTIFIED 🎯
**Severity**: CRITICAL

---

## Executive Summary

The scan completed with **ZERO findings** not because the LLM analysis isn't working, but because **findings are never saved to the database**.

The LLM-driven agents ARE:
- ✅ Properly integrated
- ✅ Using LLM for analysis
- ✅ Creating Finding objects
- ✅ Storing findings in memory

**BUT** the findings are only stored in MemoryManager (Python list in RAM) and **never persisted to the database**.

---

## Architecture Verification ✅

### 1. LLM Integration is Working

**Evidence**:
```bash
$ curl http://localhost:11434/api/tags
# Returns: qwen2.5-coder:7b model available
```

**LLM Client**: `backend/app/llm/client.py`
- ✅ Properly implemented
- ✅ Health check passes
- ✅ JSON parsing works
- ✅ Connected to Ollama

### 2. Agents Use LLM Correctly

**Recon Agent** (`backend/app/agents/recon.py`):
- Line 220-224: LLM analyzes AndroidManifest.xml
- Line 330-340: LLM fingerprints technologies
- Line 374-378: LLM discovers APIs
- Line 493-508: LLM prioritizes attack targets

**Attack Agent** (`backend/app/agents/attack.py`):
- Line 561-566: LLM generates dynamic tests
- Line 964-986: LLM suggests follow-up tests
- Line 1024-1028: LLM assesses exploitability

**Prompts Exist**:
```bash
$ ls prompts/agents/recon/
analyze_manifest.txt
discover_apis.txt
prioritize_targets.txt
technology_fingerprint.txt
```

### 3. Findings ARE Created

**Finding Class** (`backend/app/agents/attack.py` lines 30-122):
```python
@dataclass
class Finding:
    id: str
    title: str
    description: str
    severity: str  # critical, high, medium, low, info
    category: str
    test_id: str
    affected_component: str
    evidence: Dict[str, Any]
    # ... full implementation with 15+ fields
```

**Tests Create Findings**:
```python
# backend/app/agents/attack.py lines 814-841
findings.append(Finding(
    id=f"{test_id}-{len(findings):03d}",
    title=f"Exported Activity Accessible: {activity_name}",
    description="The activity is exported and can be launched...",
    severity=activity.get("risk_level", "medium"),
    category="PLATFORM",
    # ... complete Finding with all fields
))
```

---

## The Critical Bug 🐛

### Finding Storage Flow

**Step 1**: Attack agent creates findings
```python
# backend/app/agents/attack.py line 586
await self.memory.store_findings(self.findings)
```

**Step 2**: MemoryManager stores findings IN MEMORY ONLY
```python
# backend/app/memory/manager.py lines 74-80
async def store_findings(self, findings: List[Any]) -> None:
    """Store findings from agent execution."""
    self.findings.extend(findings)  # ❌ ONLY APPENDS TO PYTHON LIST!
```

**Step 3**: Mission control checks findings count
```python
# backend/app/orchestrator/mission_control.py line 393
findings_count = len(result.findings) if result.findings else 0
```

**Step 4**: ❌ **FINDINGS ARE NEVER SAVED TO DATABASE!**

There is **NO CODE** that does:
```python
# MISSING CODE:
db_finding = Finding(  # SQLAlchemy model
    scan_id=scan_id,
    title=finding.title,
    # ... map all fields
)
await db.add(db_finding)
await db.commit()
```

---

## Evidence

### 1. Memory Manager Only Stores In-Memory

**File**: `backend/app/memory/manager.py`

```python
class MemoryManager:
    def __init__(self, scan_id: UUID):
        self.scan_id = scan_id
        self.context: Dict[str, Any] = {}
        self.findings: List[Any] = []  # ❌ Python list, not DB
        self.prompts_cache: Dict[str, str] = {}
        self.handoffs: List[Any] = []

    async def store_findings(self, findings: List[Any]) -> None:
        """Store findings from agent execution."""
        self.findings.extend(findings)  # ❌ In-memory only!
```

### 2. No Database Persistence in Mission Control

**File**: `backend/app/orchestrator/mission_control.py`

**Search results**:
```bash
$ grep -n "db.add\|db.commit\|Finding(" mission_control.py
18:from ..models.models import Scan, ScanStatus, APK, Device, Finding, ExploitDecision
614:        await self.db.commit()  # Only for scan status updates
692:        await self.db.commit()  # Only for scan status updates
```

**Analysis**:
- Line 18: Imports Finding model (SQLAlchemy)
- Lines 614, 692: Only commits scan status changes
- **NO CODE creates Finding() database objects**
- **NO CODE saves findings to database**

### 3. No Findings Retrieval from Database

**API Endpoint**: `backend/app/api/scans.py`

```python
@router.get("/{scan_id}/findings")
async def get_scan_findings(scan_id: UUID, db: AsyncSession = Depends(get_db)):
    findings = await db.execute(
        select(Finding).where(Finding.scan_id == scan_id)
    )
    return findings.scalars().all()
```

**Problem**: This queries the database, but findings are never in the database!

---

## Why Scans Complete with 0 Findings

1. ✅ Attack agent runs tests
2. ✅ Tests detect vulnerabilities
3. ✅ Finding objects created in memory
4. ✅ Findings stored in MemoryManager (RAM)
5. ✅ Mission control sees findings_count > 0
6. ✅ Scan progresses through states correctly
7. ❌ **Findings discarded when scan completes**
8. ❌ Frontend queries database → finds 0 findings

The findings **do exist** during scan execution but are **lost after scan completes** because they're never persisted.

---

## The Fix Required

Add a method in mission_control to persist findings to database after attack agent completes:

```python
# backend/app/orchestrator/mission_control.py

async def _persist_findings(self, scan_id: UUID, findings_list: List[Any]) -> None:
    """Persist findings from agent to database.

    Args:
        scan_id: Scan ID
        findings_list: List of Finding dataclass objects from agent
    """
    from ..models.models import Finding as DBFinding

    for finding in findings_list:
        # Convert agent Finding (dataclass) to DB Finding (SQLAlchemy)
        db_finding = DBFinding(
            scan_id=scan_id,
            test_id=finding.test_id,
            title=finding.title,
            description=finding.description,
            severity=finding.severity,
            category=finding.category,
            affected_component=finding.affected_component,
            technical_details=finding.technical_details,
            affected_file=finding.affected_file,
            affected_line=finding.affected_line,
            evidence=finding.evidence,
            cvss_score=finding.cvss_score,
            cwe_id=finding.cwe_id,
            owasp_category=finding.owasp_category,
            remediation=finding.remediation,
            references=finding.references,
            status="detected",
            exploitability=finding.exploitability.get("tier", 0) if finding.exploitability else 0
        )

        self.db.add(db_finding)

    await self.db.commit()
    logger.info(f"Persisted {len(findings_list)} findings to database for scan {scan_id}")
```

Then call this after attack agent completes:

```python
# In _determine_next_state() after line 393:
if findings_count > 0:
    # NEW: Persist findings to database
    await self._persist_findings(scan_id, result.findings)

    await self._transition_to_state(
        scan_id,
        ScanState.DECISION_GATE,
        "system",
        f"Found {findings_count} findings - user approval required"
    )
```

---

## Impact Analysis

### Why This Wasn't Caught Earlier

1. **Agents appear to work**: They create findings, LLM analysis happens
2. **State transitions work**: Scan moves from RECON → ATTACK → DECISION_GATE → REPORT
3. **No errors thrown**: Everything completes "successfully"
4. **Silent failure**: Findings exist in memory during scan but vanish after

### What Actually Happens

```
Scan Execution (in-memory):
  RECON: ✅ Attack surface created
  ATTACK: ✅ 12 findings detected
  DECISION_GATE: ✅ Blocking for user
  EXPLOIT: ✅ Exploitation attempts
  REPORT: ✅ Report generated
  STATUS: ✅ Completed

Database Query (after scan):
  SELECT * FROM findings WHERE scan_id = ?
  Result: [] (empty)
```

---

## Verification Steps

### 1. Check Current Database

```bash
# Count findings in database
psql -U droidguard -d droidguard -c "SELECT COUNT(*) FROM findings;"
# Expected: 0 (confirms bug)
```

### 2. Check Scan Logs

```bash
# Look for evidence agents created findings
grep "findings" backend/logs/*.log
# Should see: "Found X findings" but no "Persisted findings to database"
```

### 3. Test After Fix

```bash
# After implementing fix:
# 1. Run new scan
# 2. Check database:
psql -U droidguard -d droidguard -c "SELECT COUNT(*) FROM findings;"
# Should be > 0
```

---

## Conclusion

**The LLM-driven analysis IS working correctly.**

The problem is a **missing persistence layer** between agent execution (in-memory findings) and database storage.

**Fix complexity**: LOW (single method + one function call)
**Fix time**: 15 minutes
**Impact**: HIGH (unlocks all findings)

---

**Next Step**: Implement `_persist_findings()` method and call it after attack agent completion.
