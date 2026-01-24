# DroidGuard AI v2.0 - API Specification

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: REQUIREMENTS.md, ARCHITECTURE.md
```

---

## 1. API OVERVIEW

### Base URL
```
http://localhost:8000/api/v1
```

### Authentication
All endpoints except `/health` and `/auth/*` require JWT Bearer token.

```
Authorization: Bearer <jwt_token>
```

### Response Format
All responses follow this structure:

**Success:**
```json
{
  "data": { ... },
  "meta": {
    "timestamp": "2026-01-23T12:00:00Z",
    "request_id": "uuid"
  }
}
```

**Error:**
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human readable message",
    "details": { ... }
  },
  "meta": {
    "timestamp": "2026-01-23T12:00:00Z",
    "request_id": "uuid"
  }
}
```

### HTTP Status Codes
| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request (validation error) |
| 401 | Unauthorized (missing/invalid token) |
| 403 | Forbidden (insufficient permissions) |
| 404 | Not Found |
| 409 | Conflict (duplicate resource) |
| 422 | Unprocessable Entity |
| 429 | Rate Limited |
| 500 | Internal Server Error |

---

## 2. AUTHENTICATION ENDPOINTS

### POST /auth/register
Create new user account and team.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "securepassword123",
  "name": "John Doe"
}
```

**Response (201):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "name": "John Doe",
    "role": "admin",
    "team_id": "uuid",
    "is_active": true,
    "created_at": "2026-01-23T12:00:00Z"
  }
}
```

### POST /auth/login
Authenticate and receive JWT token.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": { ... }
}
```

### GET /auth/me
Get current authenticated user.

**Response (200):**
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "name": "John Doe",
  "role": "admin",
  "team_id": "uuid",
  "is_active": true,
  "created_at": "2026-01-23T12:00:00Z",
  "last_login": "2026-01-23T11:00:00Z"
}
```

---

## 3. DEVICE ENDPOINTS

### GET /devices
List all connected devices.

**Response (200):**
```json
{
  "devices": [
    {
      "id": "uuid",
      "serial": "emulator-5554",
      "model": "Pixel 6 Pro",
      "android_version": "13",
      "sdk_version": 33,
      "is_rooted": true,
      "is_emulator": true,
      "status": "connected",
      "last_seen": "2026-01-23T12:00:00Z"
    }
  ]
}
```

### POST /devices/discover
Trigger device discovery via ADB.

**Response (200):**
```json
{
  "discovered": 2,
  "devices": [
    { "serial": "emulator-5554", "status": "connected" },
    { "serial": "R5CT12345", "status": "connected" }
  ]
}
```

### POST /devices/connect
Connect to a specific device.

**Request:**
```json
{
  "serial": "emulator-5554"
}
```

**Response (200):**
```json
{
  "id": "uuid",
  "serial": "emulator-5554",
  "model": "Pixel 6 Pro",
  "android_version": "13",
  "sdk_version": 33,
  "is_rooted": true,
  "is_emulator": true,
  "status": "connected"
}
```

### GET /devices/{id}
Get device details.

**Response (200):**
```json
{
  "id": "uuid",
  "serial": "emulator-5554",
  "model": "Pixel 6 Pro",
  "android_version": "13",
  "sdk_version": 33,
  "is_rooted": true,
  "is_emulator": true,
  "status": "connected",
  "last_seen": "2026-01-23T12:00:00Z",
  "metadata": {
    "cpu_abi": "arm64-v8a",
    "screen_density": 420,
    "frida_version": "16.1.4"
  }
}
```

---

## 4. APK ENDPOINTS

### POST /apks/upload
Upload an APK file.

**Request:**
```
Content-Type: multipart/form-data
file: <binary APK data>
```

**Response (201):**
```json
{
  "id": "uuid",
  "package_name": "com.example.app",
  "version_name": "1.0.0",
  "version_code": 1,
  "sha256": "abc123...",
  "file_size": 15728640,
  "min_sdk": 21,
  "target_sdk": 33,
  "uploaded_at": "2026-01-23T12:00:00Z"
}
```

### GET /apks
List uploaded APKs.

**Query Parameters:**
- `package_name` (optional): Filter by package
- `page` (default: 1): Page number
- `per_page` (default: 20): Items per page

**Response (200):**
```json
{
  "apks": [ ... ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 45,
    "pages": 3
  }
}
```

### GET /apks/{id}
Get APK details.

### DELETE /apks/{id}
Delete an APK.

---

## 5. SCAN ENDPOINTS

### POST /scans
Create and start a new scan.

**Request:**
```json
{
  "apk_id": "uuid",
  "device_id": "uuid",
  "autonomy_level": "semi_auto",
  "build_type": "production",
  "categories": ["STORAGE", "PLATFORM", "NETWORK", "CRYPTO", "API"],
  "config": {
    "exploitation_enabled": true,
    "api_testing_enabled": true,
    "binary_analysis_enabled": false,
    "timeout_per_test": 60,
    "skip_tests": []
  }
}
```

**Autonomy Levels:**
- `manual` (0): Agent suggests, user executes
- `guided` (1): Agent executes with step approval
- `semi_auto` (2): Agent tests, stops at exploitation gate
- `full_auto` (3): Agent runs everything

**Build Types:**
- `development`: Skip hardening tests
- `staging`: Mixed approach
- `production`: Full testing
- `custom`: User-defined

**Response (201):**
```json
{
  "id": "uuid",
  "apk_id": "uuid",
  "device_id": "uuid",
  "status": "pending",
  "autonomy_level": "semi_auto",
  "build_type": "production",
  "categories": ["STORAGE", "PLATFORM", "NETWORK", "CRYPTO", "API"],
  "config": { ... },
  "progress": 0,
  "current_phase": null,
  "current_agent": null,
  "started_at": null,
  "created_at": "2026-01-23T12:00:00Z"
}
```

### GET /scans
List scans.

**Query Parameters:**
- `status` (optional): Filter by status
- `page`, `per_page`: Pagination

### GET /scans/{id}
Get scan details.

**Response (200):**
```json
{
  "id": "uuid",
  "apk": {
    "id": "uuid",
    "package_name": "com.example.app",
    "version_name": "1.0.0"
  },
  "device": {
    "id": "uuid",
    "serial": "emulator-5554",
    "model": "Pixel 6 Pro"
  },
  "status": "waiting_user",
  "autonomy_level": "semi_auto",
  "build_type": "production",
  "categories": ["STORAGE", "PLATFORM", "NETWORK", "CRYPTO", "API"],
  "progress": 65,
  "current_phase": "detection",
  "current_agent": "attack",
  "started_at": "2026-01-23T12:00:00Z",
  "completed_at": null,
  "attack_surface": {
    "exported_components": 12,
    "api_endpoints": 8,
    "high_value_targets": 5
  },
  "findings_summary": {
    "total": 15,
    "critical": 2,
    "high": 5,
    "medium": 6,
    "low": 2,
    "info": 0
  }
}
```

### POST /scans/{id}/pause
Pause a running scan.

### POST /scans/{id}/resume
Resume a paused scan.

### POST /scans/{id}/cancel
Cancel a scan.

---

## 6. USER DECISION GATE ENDPOINTS

### GET /scans/{id}/decisions
Get pending exploitation decisions.

**Response (200):**
```json
{
  "scan_id": "uuid",
  "status": "waiting_user",
  "timeout_at": "2026-01-23T13:00:00Z",
  "findings_pending_decision": [
    {
      "id": "uuid",
      "test_id": "PLATFORM-004",
      "title": "SQL Injection in UserContentProvider",
      "description": "The content provider allows SQL injection via the 'id' parameter",
      "category": "PLATFORM",
      "severity": "critical",
      "cvss_score": 9.1,
      "affected_component": "com.example.app.provider.UserProvider",
      "exploitability": {
        "exploitable": true,
        "confidence": 0.92,
        "tier": 2,
        "reasoning": "Content provider exported without permissions, raw query used with user input"
      },
      "recommended_action": "simple_poc",
      "tool_sources": ["mobsf", "jadx", "manual"]
    }
  ],
  "bulk_actions_available": true
}
```

### POST /scans/{id}/decisions
Submit exploitation decisions.

**Request:**
```json
{
  "decisions": [
    {
      "finding_id": "uuid",
      "decision": "simple_poc"
    },
    {
      "finding_id": "uuid",
      "decision": "offline_guide"
    },
    {
      "finding_id": "uuid",
      "decision": "skip"
    }
  ]
}
```

**Decision Options:**
- `skip`: Report as-is, no exploitation
- `simple_poc`: Execute safe Tier 0-2 PoC
- `offline_guide`: Generate manual exploitation guide

**Response (200):**
```json
{
  "accepted": 3,
  "scan_status": "running",
  "message": "Decisions accepted. Exploitation phase starting."
}
```

### POST /scans/{id}/decisions/bulk
Apply bulk decision to multiple findings.

**Request:**
```json
{
  "decision": "simple_poc",
  "filter": {
    "severity": ["critical", "high"],
    "exploitable": true
  }
}
```

---

## 7. AGENT ENDPOINTS

### GET /scans/{id}/agents
Get status of all agents for a scan.

**Response (200):**
```json
{
  "scan_id": "uuid",
  "agents": {
    "recon": {
      "status": "completed",
      "started_at": "2026-01-23T12:00:00Z",
      "completed_at": "2026-01-23T12:05:00Z",
      "metrics": {
        "components_analyzed": 45,
        "apis_discovered": 8,
        "execution_time_seconds": 300
      }
    },
    "attack": {
      "status": "completed",
      "started_at": "2026-01-23T12:05:00Z",
      "completed_at": "2026-01-23T12:35:00Z",
      "metrics": {
        "tests_executed": 42,
        "findings_discovered": 15,
        "execution_time_seconds": 1800
      }
    },
    "exploit": {
      "status": "running",
      "started_at": "2026-01-23T12:36:00Z",
      "current_task": "Generating PoC for PLATFORM-004"
    },
    "report": {
      "status": "idle"
    }
  }
}
```

### GET /scans/{id}/agents/{type}
Get detailed agent information.

**Path Parameters:**
- `type`: `recon` | `attack` | `exploit` | `report`

### POST /scans/{id}/agents/{type}/intervene
Manual intervention in agent execution (for guided mode).

**Request:**
```json
{
  "action": "approve" | "reject" | "modify",
  "task_id": "uuid",
  "modifications": { ... }
}
```

---

## 8. FINDINGS ENDPOINTS

### GET /findings
List findings across all scans.

**Query Parameters:**
- `scan_id` (optional): Filter by scan
- `severity` (optional): Filter by severity (comma-separated)
- `category` (optional): Filter by category
- `status` (optional): Filter by status
- `exploitable` (optional): Filter by exploitability (true/false)
- `page`, `per_page`: Pagination

**Response (200):**
```json
{
  "findings": [
    {
      "id": "uuid",
      "scan_id": "uuid",
      "test_id": "PLATFORM-004",
      "title": "SQL Injection in UserContentProvider",
      "category": "PLATFORM",
      "severity": "critical",
      "cvss_score": 9.1,
      "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N",
      "affected_component": "com.example.app.provider.UserProvider",
      "status": "confirmed",
      "user_decision": "simple_poc",
      "confidence": 92,
      "created_at": "2026-01-23T12:30:00Z"
    }
  ],
  "pagination": { ... }
}
```

### GET /findings/{id}
Get full finding details.

**Response (200):**
```json
{
  "id": "uuid",
  "scan_id": "uuid",
  "test_id": "PLATFORM-004",
  "title": "SQL Injection in UserContentProvider",
  "description": "The UserContentProvider is exported without requiring any permissions...",
  "category": "PLATFORM",
  "severity": "critical",
  "cvss_score": 9.1,
  "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N",
  "affected_component": "com.example.app.provider.UserProvider",
  "affected_file": "com/example/app/provider/UserProvider.java",
  "affected_line": 45,
  
  "detection_walkthrough": "### Detection Walkthrough\n\n**Step 1: Manifest Analysis**\n...",
  "exploitation_walkthrough": "### Exploitation Walkthrough\n\n**Step 1: Craft Malicious Query**\n...",
  "remediation": "### Remediation\n\n**Immediate Fix:**\n- Add permission requirement...",
  
  "exploitability": {
    "exploitable": true,
    "confidence": 0.92,
    "tier": 2,
    "reasoning": "Content provider exported without permissions, raw query used"
  },
  "user_decision": "simple_poc",
  "poc_code": "adb shell content query --uri 'content://com.example.app.provider/users' --where \"_id='1' OR '1'='1'\"",
  "evidence": {
    "screenshots": ["/evidence/scan123/finding456/sqli_result.png"],
    "adb_output": "Row: 0 _id=1, username=admin, password_hash=...",
    "logcat": "..."
  },
  "offline_guide": null,
  
  "tool_sources": ["mobsf", "jadx", "manual"],
  "confidence": 92,
  "status": "confirmed",
  "created_at": "2026-01-23T12:30:00Z"
}
```

### PATCH /findings/{id}
Update finding status.

**Request:**
```json
{
  "status": "false_positive",
  "notes": "This is expected behavior per documentation"
}
```

### GET /findings/{id}/evidence
Get evidence files for a finding.

**Response (200):**
```json
{
  "finding_id": "uuid",
  "evidence": {
    "screenshots": [
      {
        "name": "sqli_result.png",
        "url": "/api/v1/evidence/uuid/sqli_result.png",
        "size": 45678,
        "captured_at": "2026-01-23T12:32:00Z"
      }
    ],
    "logs": {
      "adb_output": "Row: 0 _id=1, username=admin...",
      "logcat": "...",
      "frida_output": "..."
    },
    "traffic": {
      "request": "...",
      "response": "..."
    }
  }
}
```

---

## 9. REPORT ENDPOINTS

### POST /reports/generate
Generate report for a scan.

**Request:**
```json
{
  "scan_id": "uuid",
  "formats": ["markdown", "pdf"],
  "options": {
    "include_evidence": true,
    "include_offline_guides": true,
    "executive_summary": true,
    "target_platform": "hackerone"
  }
}
```

**Response (202):**
```json
{
  "report_id": "uuid",
  "scan_id": "uuid",
  "status": "generating",
  "formats": ["markdown", "pdf"],
  "estimated_completion": "2026-01-23T12:45:00Z"
}
```

### GET /reports
List generated reports.

### GET /reports/{id}
Get report metadata.

**Response (200):**
```json
{
  "id": "uuid",
  "scan_id": "uuid",
  "format": "markdown",
  "file_path": "/reports/scan_uuid/report.md",
  "file_size": 45678,
  "generated_at": "2026-01-23T12:45:00Z",
  "metadata": {
    "findings_included": 15,
    "critical": 2,
    "high": 5
  }
}
```

### GET /reports/{id}/download
Download report file.

**Response:** File download with appropriate Content-Type

---

## 10. AUDIT ENDPOINTS

### GET /scans/{id}/audit
Get audit trail for a scan.

**Query Parameters:**
- `agent` (optional): Filter by agent
- `action` (optional): Filter by action type
- `status` (optional): Filter by status
- `from`, `to` (optional): Time range

**Response (200):**
```json
{
  "scan_id": "uuid",
  "entries": [
    {
      "id": "uuid",
      "timestamp": "2026-01-23T12:00:00Z",
      "agent": "recon",
      "action": "extract_apk",
      "target": "/storage/apks/uuid.apk",
      "status": "success",
      "execution_time_ms": 1234,
      "user_approved": false
    },
    {
      "id": "uuid",
      "timestamp": "2026-01-23T12:35:00Z",
      "agent": "attack",
      "action": "execute_test",
      "target": "PLATFORM-004",
      "input_data": {"test_config": {}},
      "output_data": {"finding_id": "uuid"},
      "status": "success",
      "execution_time_ms": 5678,
      "user_approved": false
    }
  ],
  "pagination": { ... }
}
```

---

## 11. TEAM ENDPOINTS

### GET /team
Get current team info.

### POST /team/invite
Invite member to team (admin only).

**Request:**
```json
{
  "email": "newmember@example.com",
  "role": "member"
}
```

### DELETE /team/{user_id}
Remove member from team (admin only).

---

## 12. WEBSOCKET ENDPOINTS

### WS /ws/scan/{id}
Real-time scan updates.

**Events Sent by Server:**

```json
// Scan progress update
{
  "type": "scan_progress",
  "scan_id": "uuid",
  "status": "running",
  "progress": 45,
  "phase": "detection",
  "agent": "attack",
  "message": "Running STORAGE tests (6/8)"
}

// Finding discovered
{
  "type": "finding_discovered",
  "scan_id": "uuid",
  "finding": {
    "id": "uuid",
    "title": "Hardcoded API Key",
    "severity": "high",
    "category": "STORAGE"
  }
}

// User decision required (IMPORTANT)
{
  "type": "user_decision_required",
  "scan_id": "uuid",
  "findings_count": 15,
  "timeout_at": "2026-01-23T13:00:00Z",
  "message": "Detection complete. Please review findings and select exploitation actions."
}

// Agent handoff
{
  "type": "agent_handoff",
  "scan_id": "uuid",
  "from_agent": "recon",
  "to_agent": "attack",
  "confidence": 0.85
}

// Scan complete
{
  "type": "scan_complete",
  "scan_id": "uuid",
  "summary": {
    "total_findings": 15,
    "exploited": 8,
    "offline_guides": 3,
    "skipped": 4,
    "duration_seconds": 3600
  }
}

// Error
{
  "type": "scan_error",
  "scan_id": "uuid",
  "error": "Device disconnected",
  "recoverable": true
}
```

### WS /ws/device/{id}/stream
Real-time device screen stream (scrcpy).

**Binary frames:** H.264 video frames for MSE playback

---

## 13. HEALTH & SYSTEM

### GET /health
Health check endpoint (no auth required).

**Response (200):**
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "components": {
    "database": "healthy",
    "redis": "healthy",
    "ollama": "healthy",
    "adb": "healthy"
  }
}
```

### GET /system/info
System information (admin only).

**Response (200):**
```json
{
  "version": "2.0.0",
  "environment": "production",
  "features": {
    "rag_enabled": false,
    "exploitation_enabled": true,
    "api_testing_enabled": true,
    "binary_analysis_enabled": false
  },
  "limits": {
    "max_upload_size_mb": 500,
    "rate_limit_per_minute": 100
  }
}
```
