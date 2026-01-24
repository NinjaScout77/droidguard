# DroidGuard AI v2.0 - Requirements Specification

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: None (root document)
```

---

## 1. EXECUTIVE SUMMARY

DroidGuard AI v2.0 is an **agentic, multi-agent Android security testing platform** designed for daily use by bug bounty hunters and security engineers. The system autonomously discovers, validates, and reports vulnerabilities in Android APKs, APIs, and native binaries using specialized AI agents with intelligent handoffs.

### Key Differentiators
- **Multi-Agent Architecture**: Specialized agents (Recon, Attack, Exploit, Report) with autonomous decision-making
- **User-Controlled Autonomy**: 4 levels from manual to full-auto
- **Mandatory Exploitation Gate**: User approval required before any exploitation
- **Non-Aggressive Exploitation**: Safe PoCs only; advanced attacks generate offline guides
- **Hybrid Test Cases**: Pre-defined MASVS tests + dynamic context-aware test generation
- **Full Audit Trail**: Every action logged for compliance and debugging

---

## 2. FUNCTIONAL REQUIREMENTS

### FR-001: User Authentication & Authorization

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-001.1 | System shall support user registration with email/password | Must |
| FR-001.2 | System shall authenticate users via JWT tokens (24h expiry) | Must |
| FR-001.3 | System shall support two roles: `admin` and `member` | Must |
| FR-001.4 | System shall create a default team on user registration | Must |
| FR-001.5 | Admins shall be able to invite members to their team | Should |
| FR-001.6 | Passwords shall be hashed using bcrypt | Must |

**API Endpoints:**
```
POST /api/v1/auth/register     - Register new user + team
POST /api/v1/auth/login        - Login, receive JWT
GET  /api/v1/auth/me           - Get current user info
POST /api/v1/team/invite       - Invite team member (admin only)
```

---

### FR-002: Device Management

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-002.1 | System shall discover connected Android devices via ADB | Must |
| FR-002.2 | System shall display device info (model, Android version, root status) | Must |
| FR-002.3 | System shall support both physical devices and emulators | Must |
| FR-002.4 | System shall stream device screen via WebSocket (scrcpy) | Should |
| FR-002.5 | System shall detect if device is rooted | Must |
| FR-002.6 | System shall track device connection status | Must |

**API Endpoints:**
```
GET  /api/v1/devices           - List all devices
POST /api/v1/devices/discover  - Trigger device discovery
POST /api/v1/devices/connect   - Connect to specific device
GET  /api/v1/devices/{id}      - Get device details
WS   /ws/device/{id}/stream    - Real-time screen stream
```

---

### FR-003: APK Management

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-003.1 | System shall accept APK uploads up to 500MB | Must |
| FR-003.2 | System shall extract APK metadata (package, version, SDK) | Must |
| FR-003.3 | System shall deduplicate APKs by SHA256 hash | Must |
| FR-003.4 | System shall store APKs securely with access control | Must |
| FR-003.5 | System shall support multiple versions of same package | Should |

**API Endpoints:**
```
POST /api/v1/apks/upload       - Upload APK file
GET  /api/v1/apks              - List uploaded APKs
GET  /api/v1/apks/{id}         - Get APK details
DELETE /api/v1/apks/{id}       - Delete APK
```

---

### FR-004: Scan Configuration & Execution

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-004.1 | System shall support 4 autonomy levels | Must |
| FR-004.2 | System shall support 4 build types with different test strategies | Must |
| FR-004.3 | System shall allow category selection before scan | Must |
| FR-004.4 | System shall provide scan presets (Quick, Standard, Deep, Bug Bounty) | Should |
| FR-004.5 | System shall emit real-time progress via WebSocket | Must |
| FR-004.6 | System shall support pause/resume of scans | Should |
| FR-004.7 | System shall enforce rate limiting on device commands | Must |

**Autonomy Levels:**
```
Level 0 - Manual:     Agent suggests, user executes everything
Level 1 - Guided:     Agent executes with approval at each step
Level 2 - Semi-Auto:  Agent executes tests, stops at exploitation gate
Level 3 - Full-Auto:  Agent executes everything, reports at end
```

**Build Types:**
```
Development:  Skip bypass tests, focus on logic flaws
Staging:      Mixed approach, auto-detect hardening
Production:   Full testing including bypass attempts
Custom:       User defines all settings
```

**Test Categories:**
```
STORAGE    - Data at rest security (8 tests)
PLATFORM   - Android component security (8 tests)
NETWORK    - Data in transit security (6 tests)
CRYPTO     - Cryptographic implementation (6 tests)
AUTH       - Authentication & session (6 tests)
CODE       - Code quality & protection (6 tests)
RESILIENCE - Anti-tampering & detection (6 tests)
API        - Backend API security (10+ tests)
BINARY     - Native library analysis (6 tests)
```

**API Endpoints:**
```
POST /api/v1/scans             - Create and start scan
GET  /api/v1/scans             - List scans
GET  /api/v1/scans/{id}        - Get scan details
POST /api/v1/scans/{id}/pause  - Pause scan
POST /api/v1/scans/{id}/resume - Resume scan
POST /api/v1/scans/{id}/cancel - Cancel scan
WS   /ws/scan/{id}             - Real-time scan progress
```

---

### FR-005: Multi-Agent System

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-005.1 | System shall implement 4 specialized agents | Must |
| FR-005.2 | Agents shall communicate via structured handoffs | Must |
| FR-005.3 | Each agent shall maintain its own state | Must |
| FR-005.4 | Agents shall use shared memory system | Must |
| FR-005.5 | Agent decisions shall be logged for audit | Must |

**Agents:**
```
Recon Agent:   APK analysis → Attack surface document
Attack Agent:  Detection tests → Findings with exploitability
Exploit Agent: PoC generation → Evidence + offline guides
Report Agent:  Report writing → Bug bounty ready reports
```

**API Endpoints:**
```
GET  /api/v1/scans/{id}/agents          - Get agent statuses
GET  /api/v1/scans/{id}/agents/{type}   - Get specific agent details
POST /api/v1/scans/{id}/agents/{type}/intervene - Manual intervention
```

---

### FR-006: User Decision Gate (MANDATORY)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-006.1 | System SHALL stop after detection and present findings | Must |
| FR-006.2 | System SHALL display exploitability assessment per finding | Must |
| FR-006.3 | User SHALL select action per finding: Skip/Simple PoC/Offline Guide | Must |
| FR-006.4 | System SHALL support bulk actions for efficiency | Should |
| FR-006.5 | System SHALL NOT proceed to exploitation without user approval | Must |
| FR-006.6 | Gate SHALL have configurable timeout (default: 1 hour) | Should |

**User Decision Options:**
```
Skip:          Report finding as-is, no exploitation attempt
Simple PoC:    Execute safe, automated Tier 0-2 exploitation
Offline Guide: Generate detailed manual exploitation guide (Tier 3-4)
```

**API Endpoints:**
```
GET  /api/v1/scans/{id}/decisions       - Get pending decisions
POST /api/v1/scans/{id}/decisions       - Submit decisions
WS   /ws/scan/{id}                      - Receive decision_required event
```

**WebSocket Event:**
```json
{
  "type": "user_decision_required",
  "scan_id": "uuid",
  "findings": [
    {
      "id": "uuid",
      "title": "SQL Injection in ContentProvider",
      "severity": "critical",
      "exploitability": {
        "exploitable": true,
        "confidence": 0.85,
        "tier": 2,
        "reasoning": "..."
      }
    }
  ],
  "timeout_at": "2026-01-23T14:00:00Z"
}
```

---

### FR-007: Exploitation Tiers

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-007.1 | System shall categorize exploits into 5 tiers (0-4) | Must |
| FR-007.2 | System shall ONLY automate Tiers 0-2 | Must |
| FR-007.3 | System shall generate offline guides for Tiers 3-4 | Must |
| FR-007.4 | System shall NEVER perform aggressive exploitation | Must |
| FR-007.5 | All exploitation attempts shall be logged | Must |

**Tier Definitions:**
```
Tier 0 - Detection Only:
  - Pattern/code analysis finding
  - No runtime interaction
  - Example: "Hardcoded API key found in strings.xml"

Tier 1 - Safe Validation:
  - Confirms vulnerability exists
  - Benign test payloads only
  - Example: Send ' OR '1'='1 to test field

Tier 2 - Simple PoC:
  - Minimal impact demonstration
  - Extract 1 row, take screenshot
  - Example: Read single SharedPreference value

Tier 3 - Guided Exploitation (MANUAL):
  - Step-by-step guide generated
  - User executes manually
  - Example: Full database extraction guide

Tier 4 - Advanced Chains (MANUAL):
  - Multi-step attack documentation
  - Complex exploitation paths
  - Example: RCE chain documentation
```

---

### FR-008: Findings Management

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-008.1 | System shall store all findings with full context | Must |
| FR-008.2 | System shall calculate CVSS 3.1 scores automatically | Must |
| FR-008.3 | System shall deduplicate similar findings | Should |
| FR-008.4 | System shall track finding status lifecycle | Must |
| FR-008.5 | System shall store exploitation evidence | Must |
| FR-008.6 | System shall generate detection walkthroughs | Must |
| FR-008.7 | System shall generate remediation advice | Must |

**Finding Statuses:**
```
open           - Newly discovered
confirmed      - Exploitation successful
false_positive - Marked as FP by user
fixed          - Verified as remediated
```

**API Endpoints:**
```
GET  /api/v1/findings                   - List findings (with filters)
GET  /api/v1/findings/{id}              - Get finding details
PATCH /api/v1/findings/{id}             - Update finding status
GET  /api/v1/findings/{id}/evidence     - Get exploitation evidence
```

---

### FR-009: Report Generation

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-009.1 | System shall generate reports in multiple formats | Must |
| FR-009.2 | Reports shall include detection walkthroughs | Must |
| FR-009.3 | Reports shall include exploitation walkthroughs (if applicable) | Must |
| FR-009.4 | Reports shall include CVSS scores and vectors | Must |
| FR-009.5 | Reports shall include remediation guidance | Must |
| FR-009.6 | Reports shall be bug-bounty-platform ready | Must |

**Supported Formats:**
```
markdown  - For bug bounty submissions
pdf       - For formal reports
html      - For web viewing
json      - For integration
sarif     - For SAST tool integration
```

**Report Sections:**
```
1. Executive Summary
2. Scope & Methodology
3. Findings Summary (by severity)
4. Detailed Findings
   - Description
   - CVSS Score & Vector
   - Affected Component
   - Detection Walkthrough
   - Exploitation Walkthrough
   - Evidence (screenshots, logs)
   - Remediation
   - References (OWASP, CWE)
5. Offline Exploitation Guides (appendix)
```

**API Endpoints:**
```
POST /api/v1/reports/generate           - Generate report
GET  /api/v1/reports                    - List reports
GET  /api/v1/reports/{id}               - Get report metadata
GET  /api/v1/reports/{id}/download      - Download report file
```

---

### FR-010: Audit Trail

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-010.1 | System shall log every agent action | Must |
| FR-010.2 | System shall log every tool invocation | Must |
| FR-010.3 | System shall log user decisions | Must |
| FR-010.4 | Logs shall include timestamps and execution time | Must |
| FR-010.5 | Logs shall be queryable and exportable | Should |

**Audit Log Entry:**
```json
{
  "id": "uuid",
  "timestamp": "2026-01-23T12:00:00Z",
  "scan_id": "uuid",
  "agent": "attack",
  "action": "execute_test",
  "target": "STORAGE-001",
  "input_data": {},
  "output_data": {},
  "status": "success",
  "user_approved": false,
  "execution_time_ms": 1234
}
```

**API Endpoints:**
```
GET /api/v1/scans/{id}/audit            - Get audit logs for scan
GET /api/v1/audit                       - Query all audit logs
```

---

### FR-011: CLI Interface

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-011.1 | System shall provide CLI for all major operations | Should |
| FR-011.2 | CLI shall support headless/scripted execution | Should |
| FR-011.3 | CLI shall integrate with CI/CD pipelines | Should |

**CLI Commands:**
```bash
droidguard auth login
droidguard devices list
droidguard devices connect <serial>
droidguard scan <apk> --device <id> --categories STORAGE,NETWORK --autonomy semi-auto
droidguard scan status <id>
droidguard findings list --scan <id> --severity critical,high
droidguard report generate <scan_id> --format markdown
```

---

### FR-012: RAG Integration (Future)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-012.1 | System shall support optional RAG knowledge base | Could |
| FR-012.2 | RAG shall include HackerOne report patterns | Could |
| FR-012.3 | RAG shall learn from user's successful findings | Could |
| FR-012.4 | RAG shall be toggleable via feature flag | Could |

---

## 3. NON-FUNCTIONAL REQUIREMENTS

### NFR-001: Performance

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-001.1 | API response time (95th percentile) | < 500ms |
| NFR-001.2 | Scan start time | < 30 seconds |
| NFR-001.3 | Time to first finding | < 10 minutes |
| NFR-001.4 | Full scan completion (standard) | < 2 hours |
| NFR-001.5 | Concurrent scans supported | 5 per instance |

### NFR-002: Reliability

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-002.1 | System uptime | 99% |
| NFR-002.2 | Scan completion rate | > 95% |
| NFR-002.3 | Data durability | No data loss on crash |
| NFR-002.4 | Checkpoint frequency | After each agent phase |

### NFR-003: Security

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-003.1 | Password hashing | bcrypt (cost 12) |
| NFR-003.2 | Token security | JWT HS256, 24h expiry |
| NFR-003.3 | API authentication | Required on all endpoints (except health) |
| NFR-003.4 | File upload validation | Type + size + malware check |

### NFR-004: Rate Limiting

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-004.1 | Device commands | 60/minute |
| NFR-004.2 | API requests | 100/minute |
| NFR-004.3 | LLM calls | 20/minute |
| NFR-004.4 | Exploitation attempts per finding | 3 max |

### NFR-005: Scalability

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-005.1 | APK storage | 100GB+ |
| NFR-005.2 | Findings per scan | 1000+ |
| NFR-005.3 | Scans per team | Unlimited |
| NFR-005.4 | Team members | 50+ |

---

## 4. CONSTRAINTS

### Technical Constraints
- Single Android device per scan (no parallel device testing)
- LLM context window: 8K tokens (managed via hierarchical memory)
- MCP tools run locally (no cloud tool execution)

### Business Constraints
- No aggressive exploitation (liability)
- User approval required for any exploitation
- Full audit trail for compliance

### Operational Constraints
- Docker-based deployment
- PostgreSQL for persistence
- Ollama for LLM (local inference)

---

## 5. ASSUMPTIONS

1. User has physical/emulator Android device available
2. User has authorized access to test the target APK
3. LLM (Ollama) is running and accessible
4. Sufficient disk space for APKs and evidence
5. Network connectivity for API testing (if enabled)

---

## 6. SUCCESS CRITERIA

| Metric | Target |
|--------|--------|
| Detection rate vs manual testing | > 85% |
| False positive rate | < 15% |
| Time to first finding | < 10 minutes |
| Report acceptance on bug bounty platforms | > 90% |
| User satisfaction (daily usability) | > 4/5 |
