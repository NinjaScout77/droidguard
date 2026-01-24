# Real-Time Finding Push - Complete Details

This document explains the enhanced real-time finding push system that broadcasts FULL finding details via WebSocket as soon as they're discovered during testing.

---

## Overview

When the Attack Agent discovers a vulnerability, it immediately emits a `finding.discovered` event with **complete details** including:
- Full description and technical details
- Evidence (code snippets, logs, screenshots)
- Exploitation assessment (tier, exploitability, CVSS)
- Remediation guidance
- References to documentation

The frontend receives this data in real-time and can display findings as they're discovered, without waiting for the scan to complete.

---

## Architecture

```
┌─────────────────┐
│  Attack Agent   │
│   (discovers    │
│   finding)      │
└────────┬────────┘
         │
         │ emit("finding.discovered", full_details)
         ▼
┌─────────────────┐
│  EventEmitter   │
└────────┬────────┘
         │
         │ broadcast to listeners
         ▼
┌─────────────────┐
│ WebSocket       │
│ ConnectionMgr   │
└────────┬────────┘
         │
         │ send_json(finding_data)
         ▼
┌─────────────────┐
│ Frontend Client │
│ (receives and   │
│  displays)      │
└─────────────────┘
```

---

## Finding Data Structure

### Complete Finding Object

```json
{
  "event": "finding.discovered",
  "data": {
    "scan_id": "550e8400-e29b-41d4-a716-446655440000",
    "finding": {
      // === IDENTITY ===
      "id": "STORAGE-001-001",
      "test_id": "STORAGE-001",

      // === SUMMARY (List View) ===
      "title": "Sensitive Data in SharedPreferences",
      "severity": "high",
      "category": "STORAGE",

      // === FULL DETAILS (Expandable) ===
      "description": "Application stores sensitive data in unencrypted SharedPreferences files",
      "technical_details": "SharedPreferences files are stored as XML in /data/data/{package}/shared_prefs/. Without encryption, sensitive data can be extracted if device is rooted or backup is enabled.",
      "affected_component": "SharedPreferences",
      "affected_file": "shared_prefs/*.xml",
      "affected_line": null,

      // === EVIDENCE ===
      "evidence": {
        "code_snippet": "SharedPreferences prefs = getSharedPreferences(\"app_prefs\", MODE_PRIVATE);\nprefs.edit().putString(\"api_token\", token).apply();",
        "log_output": "Found sensitive patterns in: /data/data/com.example.app/shared_prefs/app_prefs.xml\nContains: api_token, auth_token, session_id",
        "screenshot_path": null,
        "request_response": null
      },

      // === EXPLOITATION ===
      "exploitation_tier": 2,
      "exploitability": "moderate",
      "cvss_score": 7.5,
      "cwe_id": "CWE-312",
      "owasp_category": "M2:2024-Inadequate Supply Chain Security",

      // === REMEDIATION ===
      "remediation": "Use EncryptedSharedPreferences from androidx.security.crypto library...",
      "references": [
        "https://developer.android.com/topic/security/data",
        "https://github.com/OWASP/owasp-mastg/blob/master/Document/0x05d-Testing-Data-Storage.md",
        "https://cwe.mitre.org/data/definitions/312.html"
      ],

      // === METADATA ===
      "timestamp": "2026-01-24T15:30:45.123Z",
      "auto_exploitable": true,
      "status": "detected"
    }
  }
}
```

---

## Backend Implementation

### 1. Finding Dataclass (attack.py)

```python
@dataclass
class Finding:
    """Security finding with complete details."""

    # Identity
    id: str
    test_id: str

    # Summary
    title: str
    severity: str
    category: str

    # Details
    description: str
    technical_details: Optional[str] = None
    affected_component: str
    affected_file: Optional[str] = None
    affected_line: Optional[int] = None

    # Evidence
    evidence: Dict[str, Any]

    # Exploitation
    exploitability: Optional[Dict[str, Any]] = None
    cvss_score: Optional[float] = None
    cwe_id: Optional[str] = None
    owasp_category: Optional[str] = None

    # Remediation
    remediation: Optional[str] = None
    references: Optional[List[str]] = None

    # Status
    status: str = "detected"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to complete dictionary for WebSocket."""
        # Returns all fields formatted for frontend
        ...
```

### 2. Event Emission (attack.py)

```python
async def _run_test(self, test: Dict) -> List[Finding]:
    """Run security test and emit findings immediately."""
    findings = await self._test_storage(test)

    # Emit each finding as soon as it's discovered
    for finding in findings:
        await self._emit_finding_discovered(finding)

    return findings

async def _emit_finding_discovered(self, finding: Finding) -> None:
    """Emit finding.discovered event with complete details."""
    await self.events.emit("finding.discovered", {
        "scan_id": str(self.scan_id),
        "finding": finding.to_dict()  # Full details
    })
```

### 3. WebSocket Broadcasting (websocket.py)

```python
def initialize_websocket_events(event_emitter: EventEmitter):
    """Register event handlers."""

    async def on_finding_discovered(data: dict):
        """Broadcast finding with FULL DETAILS."""
        await manager.broadcast_event("finding.discovered", data)

    event_emitter.on("finding.discovered", on_finding_discovered)
```

---

## Frontend Integration

### WebSocket Connection

```typescript
const ws = new WebSocket(`ws://localhost:8000/ws/scans/${scanId}`);

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);

  if (message.type === "finding.discovered") {
    handleNewFinding(message.data.finding);
  }
};

function handleNewFinding(finding: FindingDetail) {
  // Add to findings list
  addFindingToList(finding);

  // Show notification
  showNotification(`New ${finding.severity} finding: ${finding.title}`);

  // Update counters
  updateFindingCounters(finding.severity);
}
```

### UI Display Structure

```
┌─────────────────────────────────────────────────────────────────────┐
│ 🔴 HIGH | STORAGE-001 | Sensitive Data in SharedPreferences  [2s ago]│
├─────────────────────────────────────────────────────────────────────┤
│ Application stores sensitive data in unencrypted SharedPreferences   │
│ files without proper encryption.                                     │
│                                                                       │
│ 📁 Affected: shared_prefs/*.xml                                      │
│ 🎯 CVSS: 7.5 | CWE-312 | OWASP M2:2024                              │
│ ⚡ Exploitability: Moderate (Tier 2 - Auto PoC available)            │
│                                                                       │
│ 📋 Evidence:                                                         │
│ ┌─────────────────────────────────────────────────────────────────┐ │
│ │ SharedPreferences prefs = getSharedPreferences("app_prefs"...); │ │
│ │ prefs.edit().putString("api_token", token).apply();             │ │
│ └─────────────────────────────────────────────────────────────────┘ │
│                                                                       │
│ 🔧 Remediation:                                                      │
│ Use EncryptedSharedPreferences from androidx.security.crypto...      │
│                                                                       │
│ 🔗 References: Android Security | OWASP MASTG | CWE-312             │
│                                                                       │
│ [Expand Details] [Copy Evidence] [Auto PoC] [Skip]                   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Example: SQL Injection Finding

### Backend Emission

```python
finding = Finding(
    id="API-005-001",
    test_id="API-005",
    title="SQL Injection in /api/v1/users endpoint",
    severity="critical",
    category="API",
    description="The /api/v1/users endpoint is vulnerable to SQL injection via the 'id' parameter. An attacker can extract sensitive data from the database.",
    technical_details="The parameter is directly concatenated into the SQL query without sanitization: SELECT * FROM users WHERE id = '{user_input}'",
    affected_component="UserController.getUser()",
    affected_file="com/example/app/controllers/UserController.java",
    affected_line=45,
    evidence={
        "code_snippet": "String query = \"SELECT * FROM users WHERE id = '\" + userId + \"'\";",
        "log_output": "SQLite returned 15 rows when injecting: 1' OR '1'='1",
        "request_response": {
            "request": "GET /api/v1/users?id=1' OR '1'='1",
            "response": "[{\"id\":1,\"username\":\"admin\"},{\"id\":2,\"username\":\"user\"}...]"
        }
    },
    cwe_id="CWE-89",
    owasp_category="A03:2021-Injection",
    cvss_score=9.8,
    remediation="Use parameterized queries or prepared statements. Replace direct string concatenation with: SELECT * FROM users WHERE id = ?",
    references=[
        "https://owasp.org/Top10/A03_2021-Injection/",
        "https://cwe.mitre.org/data/definitions/89.html"
    ]
)

# Emit immediately
await self._emit_finding_discovered(finding)
```

### Frontend Reception

```typescript
{
  "type": "finding.discovered",
  "data": {
    "scan_id": "...",
    "finding": {
      "id": "API-005-001",
      "test_id": "API-005",
      "title": "SQL Injection in /api/v1/users endpoint",
      "severity": "critical",
      "category": "API",
      "exploitation_tier": 2,
      "exploitability": "easy",
      "cvss_score": 9.8,
      "auto_exploitable": true,
      // ... all other fields
    }
  }
}
```

---

## Benefits

1. **Instant Feedback** - Users see findings as they're discovered, not after scan completes
2. **Complete Context** - All details available immediately for informed decisions
3. **Better UX** - Progressive disclosure keeps users engaged
4. **No Polling** - WebSocket push eliminates need for API polling
5. **Rich Details** - Evidence, remediation, and references help users understand impact

---

## Performance Considerations

- **Batching**: If finding rate is very high, consider batching (send every 100ms)
- **Connection Limits**: ConnectionManager handles multiple clients per scan
- **Dead Connection Cleanup**: Automatic cleanup of disconnected clients
- **Payload Size**: Average finding is ~2-5KB, acceptable for WebSocket

---

## Testing

### Unit Test Example

```python
@pytest.mark.asyncio
async def test_finding_discovered_event_emitted():
    """Test that findings emit complete details."""
    agent = AttackAgent(...)

    # Run test
    findings = await agent._test_storage(test)

    # Verify event was emitted
    assert len(events_emitted) == len(findings)

    # Verify complete details in event
    event_data = events_emitted[0]
    assert "finding" in event_data
    finding = event_data["finding"]
    assert finding["title"]
    assert finding["description"]
    assert finding["technical_details"]
    assert finding["evidence"]
    assert finding["remediation"]
    assert finding["references"]
```

### Manual Testing

1. Start backend: `uvicorn app.main:app --reload`
2. Connect WebSocket: `wscat -c ws://localhost:8000/ws/scans/{scan_id}`
3. Start scan
4. Watch findings stream in with full details

---

## Database Schema

The enhanced Finding model includes:

```sql
CREATE TABLE findings (
    id UUID PRIMARY KEY,
    scan_id UUID REFERENCES scans(id),

    -- Identity
    test_id VARCHAR(50),
    title VARCHAR(500),

    -- Details
    description TEXT,
    technical_details TEXT,          -- NEW
    category VARCHAR(100),

    -- Severity
    severity VARCHAR(20),
    cvss_score NUMERIC(3,1),
    cwe_id VARCHAR(20),              -- NEW
    owasp_category VARCHAR(100),     -- NEW

    -- Location
    affected_component VARCHAR(500),
    affected_file VARCHAR(500),
    affected_line INTEGER,

    -- Evidence and Remediation
    evidence JSONB,
    remediation TEXT,
    references JSONB,                -- NEW

    -- Exploitation
    exploitability JSONB,
    user_decision VARCHAR(20),
    poc_code TEXT,

    -- Metadata
    status VARCHAR(20),
    created_at TIMESTAMP,
    updated_at TIMESTAMP             -- NEW
);
```

---

## Migration

Apply database migration:

```bash
cd backend
alembic upgrade head
```

This adds the new fields to the findings table.

---

## Next Steps

1. **Phase 6**: Exploit Agent will use these detailed findings to generate PoCs
2. **Phase 9**: Frontend will display findings in real-time with rich UI
3. **Phase 10**: RAG will provide contextual remediation based on similar findings
