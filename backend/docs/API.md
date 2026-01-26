# API Reference

Complete REST API and WebSocket reference for DroidGuard AI v2.0.

## Table of Contents

- [Overview](#overview)
- [Authentication](#authentication)
- [Rate Limiting](#rate-limiting)
- [Error Handling](#error-handling)
- [Endpoints](#endpoints)
  - [Authentication](#authentication-endpoints)
  - [Devices](#device-endpoints)
  - [APKs](#apk-endpoints)
  - [Scans](#scan-endpoints)
  - [Decisions](#decision-endpoints)
  - [WebSocket](#websocket-endpoints)
- [Schemas](#schemas)
- [Examples](#examples)

## Overview

### Base URL

```
Development: http://localhost:8000
Production:  https://api.droidguard.ai
```

### API Version

All endpoints are prefixed with `/api/v1` except root and health endpoints.

### Response Format

All responses are JSON with consistent structure:

```json
{
  "id": "uuid",
  "field": "value",
  "created_at": "2024-01-27T12:00:00Z"
}
```

### Pagination

List endpoints support pagination via query parameters:

```
GET /api/v1/scans?skip=0&limit=100
```

- `skip`: Number of records to skip (default: 0)
- `limit`: Maximum records to return (default: 100, max: 1000)

## Authentication

### JWT Bearer Token

All protected endpoints require a JWT token in the `Authorization` header.

```bash
Authorization: Bearer <your_jwt_token>
```

### Obtaining a Token

```bash
# Login to get token
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "your_password"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### Token Expiry

Tokens expire after 24 hours (configurable via `JWT_EXPIRY_HOURS`).

## Rate Limiting

| Resource | Limit |
|----------|-------|
| Authentication | 10 requests/minute |
| APK Upload | 5 uploads/minute |
| Scan Creation | 10 scans/minute |
| General API | 100 requests/minute |
| LLM Operations | 20 calls/minute |

Rate limit headers:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1706356800
```

## Error Handling

### Error Response Format

```json
{
  "detail": "Error message describing what went wrong"
}
```

### HTTP Status Codes

| Code | Meaning | Description |
|------|---------|-------------|
| 200 | OK | Request successful |
| 201 | Created | Resource created successfully |
| 204 | No Content | Request successful, no response body |
| 400 | Bad Request | Invalid request parameters |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Authenticated but not authorized |
| 404 | Not Found | Resource does not exist |
| 413 | Payload Too Large | APK file exceeds size limit |
| 422 | Unprocessable Entity | Validation error |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Server error |

### Common Error Examples

**Validation Error (422)**:
```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    }
  ]
}
```

**Authentication Error (401)**:
```json
{
  "detail": "Incorrect email or password"
}
```

**Not Found (404)**:
```json
{
  "detail": "Scan not found"
}
```

## Endpoints

### Root Endpoints

#### GET /

Welcome message with API information.

**Response:**
```json
{
  "message": "DroidGuard AI v2.0 API",
  "docs": "/docs",
  "health": "/health"
}
```

#### GET /health

Health check endpoint for monitoring.

**Response:**
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "environment": "production",
  "tools": {
    "frida": "available",
    "apktool": "available",
    "jadx": "available",
    "ghidra": "not_configured"
  },
  "rag_enabled": false
}
```

---

### Authentication Endpoints

#### POST /api/v1/auth/register

Register a new user account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!",
  "name": "John Doe"
}
```

**Response (201):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "name": "John Doe",
  "role": "user",
  "is_active": true,
  "team_id": null,
  "created_at": "2024-01-27T12:00:00Z",
  "last_login": null
}
```

**Errors:**
- `400`: Email already registered

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePass123!",
    "name": "Test User"
  }'
```

---

#### POST /api/v1/auth/login

Authenticate and obtain JWT token.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "SecurePassword123!"
}
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1NTBlODQwMC1lMjliLTQxZDQtYTcxNi00NDY2NTU0NDAwMDAiLCJleHAiOjE3MDY0NDMyMDB9.abc123",
  "token_type": "bearer"
}
```

**Errors:**
- `401`: Incorrect email or password
- `403`: Inactive user

**Example:**
```bash
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"SecurePass123!"}' \
  | jq -r '.access_token')
```

---

#### GET /api/v1/auth/me

Get current authenticated user information.

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "name": "John Doe",
  "role": "user",
  "is_active": true,
  "team_id": "660e8400-e29b-41d4-a716-446655440000",
  "created_at": "2024-01-27T12:00:00Z",
  "last_login": "2024-01-27T14:30:00Z"
}
```

**Example:**
```bash
curl -X GET http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

---

### Device Endpoints

#### POST /api/v1/devices

Register a new Android device.

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "serial": "emulator-5554",
  "model": "Pixel 6",
  "android_version": "13",
  "sdk_version": 33,
  "is_rooted": true,
  "is_emulator": true
}
```

**Response (201):**
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440000",
  "serial": "emulator-5554",
  "model": "Pixel 6",
  "android_version": "13",
  "sdk_version": 33,
  "is_rooted": true,
  "is_emulator": true,
  "status": "connected",
  "last_seen": "2024-01-27T12:00:00Z",
  "metadata_json": {}
}
```

**Errors:**
- `400`: Device with serial already registered

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/devices \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "serial": "emulator-5554",
    "model": "Pixel 6",
    "android_version": "13",
    "sdk_version": 33,
    "is_rooted": true,
    "is_emulator": true
  }'
```

---

#### GET /api/v1/devices

List all registered devices.

**Headers:**
```
Authorization: Bearer <token>
```

**Query Parameters:**
- `skip` (int, optional): Pagination offset (default: 0)
- `limit` (int, optional): Max results (default: 100)

**Response (200):**
```json
[
  {
    "id": "770e8400-e29b-41d4-a716-446655440000",
    "serial": "emulator-5554",
    "model": "Pixel 6",
    "android_version": "13",
    "sdk_version": 33,
    "is_rooted": true,
    "is_emulator": true,
    "status": "connected",
    "last_seen": "2024-01-27T12:00:00Z",
    "metadata_json": {}
  }
]
```

**Example:**
```bash
curl -X GET "http://localhost:8000/api/v1/devices?skip=0&limit=10" \
  -H "Authorization: Bearer $TOKEN"
```

---

#### GET /api/v1/devices/{device_id}

Get device by ID.

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440000",
  "serial": "emulator-5554",
  "model": "Pixel 6",
  "android_version": "13",
  "sdk_version": 33,
  "is_rooted": true,
  "is_emulator": true,
  "status": "connected",
  "last_seen": "2024-01-27T12:00:00Z",
  "metadata_json": {}
}
```

**Errors:**
- `404`: Device not found

**Example:**
```bash
curl -X GET http://localhost:8000/api/v1/devices/770e8400-e29b-41d4-a716-446655440000 \
  -H "Authorization: Bearer $TOKEN"
```

---

#### PATCH /api/v1/devices/{device_id}

Update device information.

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "status": "disconnected",
  "android_version": "14"
}
```

**Response (200):**
```json
{
  "id": "770e8400-e29b-41d4-a716-446655440000",
  "serial": "emulator-5554",
  "model": "Pixel 6",
  "android_version": "14",
  "sdk_version": 33,
  "is_rooted": true,
  "is_emulator": true,
  "status": "disconnected",
  "last_seen": "2024-01-27T15:00:00Z",
  "metadata_json": {}
}
```

**Errors:**
- `404`: Device not found

---

#### DELETE /api/v1/devices/{device_id}

Delete a device.

**Headers:**
```
Authorization: Bearer <token>
```

**Response (204):**
No content

**Errors:**
- `404`: Device not found

---

### APK Endpoints

#### POST /api/v1/apks/upload

Upload an APK file for analysis.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

**Request Body:**
```
file: <apk_file>
```

**Response (201):**
```json
{
  "id": "880e8400-e29b-41d4-a716-446655440000",
  "package_name": "com.example.app",
  "version_name": "1.0.0",
  "version_code": 1,
  "file_path": "/storage/apks/abc123def456.apk",
  "sha256": "abc123def456789...",
  "file_size": 15728640,
  "min_sdk": 21,
  "target_sdk": 33,
  "uploaded_by": "550e8400-e29b-41d4-a716-446655440000",
  "uploaded_at": "2024-01-27T12:00:00Z",
  "metadata_json": {}
}
```

**Errors:**
- `400`: File must be an APK / APK already exists
- `413`: File too large (max: 500MB)

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/apks/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@/path/to/app.apk"
```

---

#### GET /api/v1/apks

List all uploaded APKs.

**Headers:**
```
Authorization: Bearer <token>
```

**Query Parameters:**
- `skip` (int, optional): Pagination offset (default: 0)
- `limit` (int, optional): Max results (default: 100)

**Response (200):**
```json
[
  {
    "id": "880e8400-e29b-41d4-a716-446655440000",
    "package_name": "com.example.app",
    "version_name": "1.0.0",
    "version_code": 1,
    "file_path": "/storage/apks/abc123.apk",
    "sha256": "abc123def456...",
    "file_size": 15728640,
    "min_sdk": 21,
    "target_sdk": 33,
    "uploaded_by": "550e8400-e29b-41d4-a716-446655440000",
    "uploaded_at": "2024-01-27T12:00:00Z",
    "metadata_json": {}
  }
]
```

**Example:**
```bash
curl -X GET http://localhost:8000/api/v1/apks \
  -H "Authorization: Bearer $TOKEN"
```

---

#### GET /api/v1/apks/{apk_id}

Get APK by ID.

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "id": "880e8400-e29b-41d4-a716-446655440000",
  "package_name": "com.example.app",
  "version_name": "1.0.0",
  "version_code": 1,
  "file_path": "/storage/apks/abc123.apk",
  "sha256": "abc123def456...",
  "file_size": 15728640,
  "min_sdk": 21,
  "target_sdk": 33,
  "uploaded_by": "550e8400-e29b-41d4-a716-446655440000",
  "uploaded_at": "2024-01-27T12:00:00Z",
  "metadata_json": {}
}
```

**Errors:**
- `404`: APK not found

---

#### DELETE /api/v1/apks/{apk_id}

Delete an APK and its associated file.

**Headers:**
```
Authorization: Bearer <token>
```

**Response (204):**
No content

**Errors:**
- `404`: APK not found

---

### Scan Endpoints

#### POST /api/v1/scans

Create a new scan.

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "apk_id": "880e8400-e29b-41d4-a716-446655440000",
  "device_id": "770e8400-e29b-41d4-a716-446655440000",
  "autonomy_level": "semi-auto",
  "build_type": "production",
  "categories": ["STORAGE", "NETWORK", "CRYPTO", "AUTH"],
  "config": {
    "timeout_minutes": 60,
    "enable_api_testing": true
  }
}
```

**Autonomy Levels:**
- `manual`: User approves every action
- `semi-auto`: User approves exploitation only (default)
- `full-auto`: Automated, safe actions only

**Build Types:**
- `debug`: Debug build with symbols
- `production`: Release build (default)

**Categories:**
- `STORAGE`: Data storage vulnerabilities
- `PLATFORM`: Android platform issues
- `NETWORK`: Network/TLS vulnerabilities
- `CRYPTO`: Cryptographic weaknesses
- `AUTH`: Authentication/authorization issues
- `CODE`: Code quality/injection flaws
- `API`: API security testing
- `RESILIENCE`: Anti-tampering/reverse engineering

**Response (201):**
```json
{
  "id": "990e8400-e29b-41d4-a716-446655440000",
  "apk_id": "880e8400-e29b-41d4-a716-446655440000",
  "device_id": "770e8400-e29b-41d4-a716-446655440000",
  "started_by": "550e8400-e29b-41d4-a716-446655440000",
  "team_id": null,
  "status": "pending",
  "autonomy_level": "semi-auto",
  "build_type": "production",
  "categories": ["STORAGE", "NETWORK", "CRYPTO", "AUTH"],
  "config": {
    "timeout_minutes": 60,
    "enable_api_testing": true
  },
  "progress": 0,
  "current_phase": null,
  "current_agent": null,
  "started_at": "2024-01-27T12:00:00Z",
  "completed_at": null
}
```

**Errors:**
- `404`: APK or device not found

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/scans \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "apk_id": "880e8400-e29b-41d4-a716-446655440000",
    "device_id": "770e8400-e29b-41d4-a716-446655440000",
    "autonomy_level": "semi-auto",
    "categories": ["STORAGE", "NETWORK", "CRYPTO"]
  }'
```

---

#### POST /api/v1/scans/{scan_id}/start

Start scan execution (non-blocking).

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "id": "990e8400-e29b-41d4-a716-446655440000",
  "status": "queued",
  "progress": 0,
  "current_phase": null,
  "current_agent": null,
  ...
}
```

**Errors:**
- `404`: Scan not found
- `403`: Access denied
- `400`: Scan already running/completed

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/scans/990e8400-e29b-41d4-a716-446655440000/start \
  -H "Authorization: Bearer $TOKEN"
```

**Note:** Scan executes in background. Use WebSocket or polling to monitor progress.

---

#### GET /api/v1/scans

List all scans (filtered by team).

**Headers:**
```
Authorization: Bearer <token>
```

**Query Parameters:**
- `skip` (int, optional): Pagination offset (default: 0)
- `limit` (int, optional): Max results (default: 100)

**Response (200):**
```json
[
  {
    "id": "990e8400-e29b-41d4-a716-446655440000",
    "apk_id": "880e8400-e29b-41d4-a716-446655440000",
    "device_id": "770e8400-e29b-41d4-a716-446655440000",
    "status": "running",
    "autonomy_level": "semi-auto",
    "progress": 45,
    "current_phase": "attack",
    "current_agent": "AttackAgent",
    "started_at": "2024-01-27T12:00:00Z",
    "completed_at": null
  }
]
```

**Example:**
```bash
curl -X GET http://localhost:8000/api/v1/scans \
  -H "Authorization: Bearer $TOKEN"
```

---

#### GET /api/v1/scans/{scan_id}

Get scan by ID.

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "id": "990e8400-e29b-41d4-a716-446655440000",
  "apk_id": "880e8400-e29b-41d4-a716-446655440000",
  "device_id": "770e8400-e29b-41d4-a716-446655440000",
  "started_by": "550e8400-e29b-41d4-a716-446655440000",
  "team_id": null,
  "status": "waiting_user",
  "autonomy_level": "semi-auto",
  "build_type": "production",
  "categories": ["STORAGE", "NETWORK", "CRYPTO", "AUTH"],
  "config": {},
  "progress": 60,
  "current_phase": "decision_gate",
  "current_agent": "DecisionGate",
  "started_at": "2024-01-27T12:00:00Z",
  "completed_at": null
}
```

**Scan Statuses:**
- `pending`: Created, not started
- `queued`: Queued for execution
- `running`: Currently executing
- `waiting_user`: Awaiting user decisions
- `paused`: Manually paused
- `completed`: Successfully completed
- `failed`: Execution failed
- `cancelled`: User cancelled

**Errors:**
- `404`: Scan not found
- `403`: Access denied

---

#### PATCH /api/v1/scans/{scan_id}

Update scan status/progress.

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "status": "paused",
  "progress": 75
}
```

**Response (200):**
```json
{
  "id": "990e8400-e29b-41d4-a716-446655440000",
  "status": "paused",
  "progress": 75,
  ...
}
```

**Errors:**
- `404`: Scan not found
- `403`: Access denied

---

#### GET /api/v1/scans/{scan_id}/findings

Get all findings for a scan.

**Headers:**
```
Authorization: Bearer <token>
```

**Query Parameters:**
- `skip` (int, optional): Pagination offset (default: 0)
- `limit` (int, optional): Max results (default: 100)

**Response (200):**
```json
[
  {
    "id": "aa0e8400-e29b-41d4-a716-446655440000",
    "scan_id": "990e8400-e29b-41d4-a716-446655440000",
    "title": "Insecure Data Storage - SharedPreferences",
    "description": "Sensitive authentication tokens stored in plaintext SharedPreferences",
    "severity": "high",
    "category": "STORAGE",
    "affected_component": "com.example.app.auth.TokenManager",
    "evidence": {
      "file": "shared_prefs/auth_prefs.xml",
      "tokens": ["access_token", "refresh_token"]
    },
    "exploitability": "easy",
    "cvss_score": 7.5,
    "user_decision": null,
    "status": "pending_decision",
    "detection_walkthrough": "...",
    "exploitation_walkthrough": null,
    "remediation": "Use Android Keystore for sensitive data",
    "created_at": "2024-01-27T12:30:00Z",
    "updated_at": "2024-01-27T12:30:00Z"
  }
]
```

**Finding Severities:**
- `critical`: CVSS 9.0-10.0
- `high`: CVSS 7.0-8.9
- `medium`: CVSS 4.0-6.9
- `low`: CVSS 0.1-3.9
- `info`: Informational

**Errors:**
- `404`: Scan not found
- `403`: Access denied

---

### Decision Endpoints

#### GET /api/v1/scans/{scan_id}/decisions

Get pending decision request for a scan.

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "scan_id": "990e8400-e29b-41d4-a716-446655440000",
  "pending": true,
  "findings": [
    {
      "id": "aa0e8400-e29b-41d4-a716-446655440000",
      "title": "Insecure Data Storage",
      "severity": "high",
      "exploit_tier": 1,
      "recommended_decision": "simple_poc"
    },
    {
      "id": "bb0e8400-e29b-41d4-a716-446655440000",
      "title": "Authentication Bypass",
      "severity": "critical",
      "exploit_tier": 4,
      "recommended_decision": "offline_guide"
    }
  ],
  "timeout_at": "2024-01-27T13:00:00Z"
}
```

**Exploit Tiers:**
- **Tier 0**: Detection only (no PoC)
- **Tier 1**: Safe, read-only PoC
- **Tier 2**: Moderate impact PoC
- **Tier 3**: High impact (offline guide only)
- **Tier 4**: Critical impact (offline guide only)

**Decision Options:**
- `skip`: Skip exploitation entirely
- `simple_poc`: Generate safe proof-of-concept
- `offline_guide`: Provide offline exploitation guide

**Errors:**
- `404`: Scan not found
- `403`: Access denied

---

#### POST /api/v1/scans/{scan_id}/decisions

Submit user decisions for findings.

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "decisions": {
    "aa0e8400-e29b-41d4-a716-446655440000": "simple_poc",
    "bb0e8400-e29b-41d4-a716-446655440000": "offline_guide",
    "cc0e8400-e29b-41d4-a716-446655440000": "skip"
  }
}
```

**Response (200):**
```json
{
  "scan_id": "990e8400-e29b-41d4-a716-446655440000",
  "decisions_count": 3,
  "message": "✅ Decisions submitted for 3 findings. Scan will continue."
}
```

**Errors:**
- `404`: Scan not found
- `403`: Access denied
- `400`: Invalid decisions

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/scans/990e8400-e29b-41d4-a716-446655440000/decisions \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "decisions": {
      "aa0e8400-e29b-41d4-a716-446655440000": "simple_poc",
      "bb0e8400-e29b-41d4-a716-446655440000": "skip"
    }
  }'
```

---

#### POST /api/v1/scans/{scan_id}/decisions/bulk

Apply bulk decision rule to all findings.

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "rule": "approve_safe"
}
```

**Bulk Rules:**
- `skip_all`: Skip all findings
- `approve_safe`: Approve tier 0-2, skip tier 3-4
- `approve_tier_0_1`: Approve tier 0-1, skip tier 2+
- `skip_tier_3_4`: Skip tier 3-4, require manual for others

**Response (200):**
```json
{
  "scan_id": "990e8400-e29b-41d4-a716-446655440000",
  "decisions_count": 5,
  "message": "✅ Bulk rule 'approve_safe' applied to 5 findings"
}
```

**Errors:**
- `404`: Scan not found
- `403`: Access denied
- `400`: Invalid rule or no findings

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/scans/990e8400-e29b-41d4-a716-446655440000/decisions/bulk \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"rule": "approve_safe"}'
```

---

#### GET /api/v1/scans/{scan_id}/findings/{finding_id}

Get detailed information for a specific finding.

**Headers:**
```
Authorization: Bearer <token>
```

**Response (200):**
```json
{
  "id": "aa0e8400-e29b-41d4-a716-446655440000",
  "title": "Insecure Data Storage - SharedPreferences",
  "description": "Sensitive authentication tokens stored in plaintext SharedPreferences without encryption",
  "severity": "high",
  "category": "STORAGE",
  "affected_component": "com.example.app.auth.TokenManager",
  "evidence": {
    "file_path": "/data/data/com.example.app/shared_prefs/auth_prefs.xml",
    "sensitive_keys": ["access_token", "refresh_token", "user_session"],
    "file_permissions": "rw-rw-r--",
    "backup_allowed": true
  },
  "exploitability": "easy",
  "cvss_score": 7.5,
  "user_decision": "simple_poc",
  "status": "exploited",
  "detection_walkthrough": "1. Run `adb shell` on rooted device\n2. Navigate to /data/data/com.example.app/shared_prefs/\n3. Read auth_prefs.xml\n4. Observe plaintext tokens",
  "exploitation_walkthrough": "PoC script generated that extracts tokens from shared preferences",
  "remediation": "Use Android Keystore System to encrypt sensitive data:\n\n```java\nKeyStore keyStore = KeyStore.getInstance(\"AndroidKeyStore\");\nkeyStore.load(null);\n\nKeyGenerator keyGenerator = KeyGenerator.getInstance(\n    KeyProperties.KEY_ALGORITHM_AES, \"AndroidKeyStore\");\n\nKeyGenParameterSpec keyGenParameterSpec = new KeyGenParameterSpec.Builder(\n    \"token_key\",\n    KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)\n    .setBlockModes(KeyProperties.BLOCK_MODE_GCM)\n    .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)\n    .build();\n\nkeyGenerator.init(keyGenParameterSpec);\nSecretKey secretKey = keyGenerator.generateKey();\n```",
  "created_at": "2024-01-27T12:30:00Z",
  "updated_at": "2024-01-27T13:15:00Z"
}
```

**Errors:**
- `404`: Finding not found
- `403`: Access denied

---

### WebSocket Endpoints

#### WS /ws/scans/{scan_id}

WebSocket endpoint for real-time scan updates.

**Connection:**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/scans/990e8400-e29b-41d4-a716-446655440000');

ws.onopen = () => {
  console.log('Connected to scan');
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Event:', data.type, data);
};
```

**Event Types:**

##### connected
Connection established.
```json
{
  "type": "connected",
  "scan_id": "990e8400-e29b-41d4-a716-446655440000",
  "message": "✅ Connected to scan 990e8400-e29b-41d4-a716-446655440000"
}
```

##### agent_progress
Agent execution progress.
```json
{
  "type": "agent_progress",
  "data": {
    "scan_id": "990e8400-e29b-41d4-a716-446655440000",
    "agent": "ReconAgent",
    "phase": "static_analysis",
    "progress": 35,
    "message": "Analyzing AndroidManifest.xml"
  }
}
```

##### finding.discovered
New vulnerability discovered.
```json
{
  "type": "finding.discovered",
  "data": {
    "scan_id": "990e8400-e29b-41d4-a716-446655440000",
    "finding_id": "aa0e8400-e29b-41d4-a716-446655440000",
    "title": "Insecure Data Storage",
    "severity": "high",
    "category": "STORAGE",
    "evidence": {...}
  }
}
```

##### user_decision_required
Decision gate reached, awaiting user input.
```json
{
  "type": "user_decision_required",
  "data": {
    "scan_id": "990e8400-e29b-41d4-a716-446655440000",
    "findings_count": 5,
    "timeout_at": "2024-01-27T13:00:00Z",
    "message": "⏸️  Scan paused. Please review findings and submit decisions."
  }
}
```

##### decisions_submitted
User decisions received.
```json
{
  "type": "decisions_submitted",
  "data": {
    "scan_id": "990e8400-e29b-41d4-a716-446655440000",
    "decisions_count": 5,
    "message": "▶️  Decisions received. Resuming scan..."
  }
}
```

##### decision_timeout
Decision timeout (defaults applied).
```json
{
  "type": "decision_timeout",
  "data": {
    "scan_id": "990e8400-e29b-41d4-a716-446655440000",
    "default_applied": "skip_all",
    "message": "⏱️  Decision timeout. All findings skipped."
  }
}
```

##### scan_completed
Scan finished successfully.
```json
{
  "type": "scan_completed",
  "data": {
    "scan_id": "990e8400-e29b-41d4-a716-446655440000",
    "duration_seconds": 1823,
    "findings_count": 12,
    "report_url": "/api/v1/scans/990e8400-e29b-41d4-a716-446655440000/report",
    "message": "✅ Scan completed successfully"
  }
}
```

##### agent_failed
Agent execution error.
```json
{
  "type": "agent_failed",
  "data": {
    "scan_id": "990e8400-e29b-41d4-a716-446655440000",
    "agent": "AttackAgent",
    "error": "Frida connection lost",
    "message": "❌ Agent failed: Frida connection lost"
  }
}
```

**Client Messages:**

##### ping/pong
Heartbeat mechanism.
```javascript
// Client sends
ws.send(JSON.stringify({
  type: 'ping',
  timestamp: Date.now()
}));

// Server responds
{
  "type": "pong",
  "timestamp": 1706356800000
}
```

##### subscribe_events
Subscribe to specific event types (future feature).
```javascript
ws.send(JSON.stringify({
  type: 'subscribe_events',
  events: ['finding.discovered', 'user_decision_required']
}));
```

**Example React Hook:**
```javascript
import { useEffect, useState } from 'react';

function useScanWebSocket(scanId) {
  const [events, setEvents] = useState([]);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/scans/${scanId}`);

    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setEvents(prev => [...prev, data]);
    };

    return () => ws.close();
  }, [scanId]);

  return { events, connected };
}
```

---

## Schemas

### Enums

#### AutonomyLevel
```python
class AutonomyLevel(str, Enum):
    MANUAL = "manual"          # User approves all actions
    SEMI_AUTO = "semi-auto"    # User approves exploitation only
    FULL_AUTO = "full-auto"    # Automated safe actions only
```

#### BuildType
```python
class BuildType(str, Enum):
    DEBUG = "debug"            # Debug build with symbols
    PRODUCTION = "production"  # Release/production build
```

#### ScanStatus
```python
class ScanStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    WAITING_USER = "waiting_user"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
```

#### FindingSeverity
```python
class FindingSeverity(str, Enum):
    CRITICAL = "critical"  # CVSS 9.0-10.0
    HIGH = "high"          # CVSS 7.0-8.9
    MEDIUM = "medium"      # CVSS 4.0-6.9
    LOW = "low"            # CVSS 0.1-3.9
    INFO = "info"          # Informational
```

#### ExploitDecision
```python
class ExploitDecision(str, Enum):
    SKIP = "skip"                  # Skip exploitation
    SIMPLE_POC = "simple_poc"      # Generate safe PoC
    OFFLINE_GUIDE = "offline_guide"  # Provide offline guide
```

---

## Examples

### Complete Scan Workflow

```bash
#!/bin/bash

# 1. Register user
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "security@example.com",
    "password": "SecurePass123!",
    "name": "Security Tester"
  }'

# 2. Login and get token
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"security@example.com","password":"SecurePass123!"}' \
  | jq -r '.access_token')

# 3. Register device
DEVICE_ID=$(curl -X POST http://localhost:8000/api/v1/devices \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "serial": "emulator-5554",
    "model": "Pixel 6",
    "android_version": "13",
    "sdk_version": 33,
    "is_rooted": true,
    "is_emulator": true
  }' | jq -r '.id')

# 4. Upload APK
APK_ID=$(curl -X POST http://localhost:8000/api/v1/apks/upload \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@vulnerable-app.apk" \
  | jq -r '.id')

# 5. Create scan
SCAN_ID=$(curl -X POST http://localhost:8000/api/v1/scans \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"apk_id\": \"$APK_ID\",
    \"device_id\": \"$DEVICE_ID\",
    \"autonomy_level\": \"semi-auto\",
    \"categories\": [\"STORAGE\", \"NETWORK\", \"CRYPTO\", \"AUTH\"]
  }" | jq -r '.id')

# 6. Start scan
curl -X POST http://localhost:8000/api/v1/scans/$SCAN_ID/start \
  -H "Authorization: Bearer $TOKEN"

# 7. Monitor via polling
while true; do
  STATUS=$(curl -s http://localhost:8000/api/v1/scans/$SCAN_ID \
    -H "Authorization: Bearer $TOKEN" | jq -r '.status')

  echo "Scan status: $STATUS"

  if [ "$STATUS" = "waiting_user" ]; then
    echo "Decision required!"
    break
  elif [ "$STATUS" = "completed" ]; then
    echo "Scan complete!"
    break
  fi

  sleep 5
done

# 8. Get pending decisions
curl http://localhost:8000/api/v1/scans/$SCAN_ID/decisions \
  -H "Authorization: Bearer $TOKEN" | jq

# 9. Submit decisions (bulk approve safe)
curl -X POST http://localhost:8000/api/v1/scans/$SCAN_ID/decisions/bulk \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"rule": "approve_safe"}'

# 10. Wait for completion
while true; do
  STATUS=$(curl -s http://localhost:8000/api/v1/scans/$SCAN_ID \
    -H "Authorization: Bearer $TOKEN" | jq -r '.status')

  if [ "$STATUS" = "completed" ]; then
    echo "Scan complete!"
    break
  fi

  sleep 5
done

# 11. Get findings
curl http://localhost:8000/api/v1/scans/$SCAN_ID/findings \
  -H "Authorization: Bearer $TOKEN" | jq
```

### WebSocket Monitoring (Python)

```python
import asyncio
import websockets
import json

async def monitor_scan(scan_id, token):
    uri = f"ws://localhost:8000/ws/scans/{scan_id}"

    async with websockets.connect(uri) as websocket:
        print(f"Connected to scan {scan_id}")

        # Listen for events
        async for message in websocket:
            event = json.loads(message)

            if event['type'] == 'connected':
                print("✅ WebSocket connected")

            elif event['type'] == 'agent_progress':
                data = event['data']
                print(f"⚙️  {data['agent']}: {data['message']} ({data['progress']}%)")

            elif event['type'] == 'finding.discovered':
                data = event['data']
                print(f"🔍 Finding: {data['title']} [{data['severity'].upper()}]")

            elif event['type'] == 'user_decision_required':
                print("⏸️  Decision required! Check /decisions endpoint")

            elif event['type'] == 'scan_completed':
                data = event['data']
                print(f"✅ Scan complete! {data['findings_count']} findings")
                break

            elif event['type'] == 'agent_failed':
                data = event['data']
                print(f"❌ Agent failed: {data['error']}")
                break

# Run
asyncio.run(monitor_scan("990e8400-e29b-41d4-a716-446655440000", "your_token"))
```

---

**Next**: [CLI Reference](CLI.md) - Command-line interface guide
