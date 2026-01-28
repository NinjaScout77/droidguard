# DroidGuard AI v2.0 - Complete Project Structure

**Generated:** January 24, 2026
**Phase:** Phase 6 Complete (Orchestrator Integration)
**Version:** v0.6.3

---

## Project Statistics

| Category | Count |
|----------|-------|
| **Total Directories** | 43 |
| **Total Files** | 122 |
| **Python Files** | 64 |
| **Markdown Files** | 28 |
| **JSON Files** | 5 |
| **YAML Files** | 2 |
| **Text Files (Prompts)** | 10 |
| **Shell Scripts** | 5 |
| **JavaScript/TypeScript** | 0 (Phase 7) |

---

## Directory Tree Structure

```
Droidv2/
├── .claude/                              # Claude Code configuration
│   └── settings.local.json
│
├── backend/                              # FastAPI backend (✅ COMPLETE)
│   ├── alembic/                          # Database migrations
│   │   ├── versions/
│   │   │   └── 001_enhance_finding_fields.py
│   │   ├── env.py
│   │   └── script.py.mako
│   │
│   ├── app/                              # Main application
│   │   ├── agents/                       # 🤖 Agent Layer (3/4 agents)
│   │   │   ├── __init__.py
│   │   │   ├── base.py                   # BaseAgent (300 lines)
│   │   │   ├── recon.py                  # ReconAgent (650 lines) ✅
│   │   │   ├── attack.py                 # AttackAgent (1400 lines) ✅
│   │   │   └── exploit.py                # ExploitAgent (1100 lines) ✅
│   │   │
│   │   ├── api/                          # 🌐 REST API Endpoints
│   │   │   ├── __init__.py
│   │   │   ├── auth.py                   # JWT authentication
│   │   │   ├── devices.py                # Device management
│   │   │   ├── apks.py                   # APK upload/management
│   │   │   ├── scans.py                  # Scan CRUD + START endpoint ✅
│   │   │   ├── decisions.py              # Decision Gate API ✅
│   │   │   ├── dependencies.py           # Dependency injection
│   │   │   └── websocket.py              # WebSocket events
│   │   │
│   │   ├── core/                         # 🔧 Core Infrastructure
│   │   │   ├── __init__.py
│   │   │   ├── config.py                 # Settings management
│   │   │   ├── database.py               # PostgreSQL connection
│   │   │   ├── events.py                 # EventEmitter
│   │   │   └── security.py               # JWT, password hashing
│   │   │
│   │   ├── llm/                          # 🧠 LLM Integration
│   │   │   ├── __init__.py
│   │   │   └── client.py                 # Ollama client
│   │   │
│   │   ├── mcp/                          # 🔌 MCP Tool Layer
│   │   │   ├── adapters/                 # MCP Server Adapters
│   │   │   │   ├── __init__.py
│   │   │   │   ├── android.py            # Android MCP (skill placeholders)
│   │   │   │   ├── apktool.py            # APKTool MCP
│   │   │   │   ├── ghidra.py             # Ghidra MCP
│   │   │   │   └── mobsf.py              # MobSF MCP
│   │   │   │
│   │   │   ├── wrappers/                 # Tool Wrappers
│   │   │   │   ├── __init__.py
│   │   │   │   ├── frida_wrapper.py      # Frida + Skill Integration ✅
│   │   │   │   ├── jadx_wrapper.py       # JADX decompiler
│   │   │   │   ├── nuclei_wrapper.py     # Nuclei scanner
│   │   │   │   └── semgrep_wrapper.py    # Semgrep SAST
│   │   │   │
│   │   │   ├── __init__.py
│   │   │   ├── base.py                   # MCPAdapter base class
│   │   │   ├── registry.py               # Tool registration
│   │   │   └── router.py                 # Capability routing
│   │   │
│   │   ├── memory/                       # 🧩 Context Management
│   │   │   ├── __init__.py
│   │   │   └── manager.py                # Memory manager
│   │   │
│   │   ├── models/                       # 📊 Database Models
│   │   │   ├── __init__.py
│   │   │   └── models.py                 # SQLAlchemy models (12 tables)
│   │   │
│   │   ├── orchestrator/                 # 🎯 Orchestration Layer ✅
│   │   │   ├── __init__.py
│   │   │   ├── workflow.py               # ScanState + ScanWorkflow (240 lines)
│   │   │   └── mission_control.py        # MissionControl (700+ lines)
│   │   │
│   │   ├── rag/                          # 🔍 RAG System (Phase 9)
│   │   │   ├── __init__.py
│   │   │   ├── embedder.py               # Embedding generation
│   │   │   ├── qdrant_client.py          # Vector DB client
│   │   │   └── query.py                  # RAG query engine
│   │   │
│   │   ├── schemas/                      # 📝 Pydantic Schemas
│   │   │   ├── __init__.py
│   │   │   ├── schemas.py                # Request/Response models
│   │   │   └── websocket.py              # WebSocket message schemas
│   │   │
│   │   ├── services/                     # 💼 Business Logic
│   │   │   ├── __init__.py
│   │   │   └── decision.py               # DecisionService
│   │   │
│   │   ├── __init__.py
│   │   └── main.py                       # FastAPI app ✅ (MissionControl initialized)
│   │
│   ├── tests/                            # 🧪 Test Suite
│   │   ├── agents/
│   │   │   ├── __init__.py
│   │   │   ├── test_recon.py
│   │   │   ├── test_attack.py
│   │   │   └── test_exploit.py
│   │   ├── __init__.py
│   │   ├── conftest.py                   # Pytest fixtures
│   │   ├── test_decisions.py
│   │   ├── test_health.py
│   │   ├── test_mcp.py
│   │   └── test_rag.py
│   │
│   ├── alembic.ini                       # Alembic config
│   ├── requirements.txt                  # Python dependencies
│   └── README.md
│
├── checkpoints/                          # 📍 Progress Tracking
│   ├── LATEST_CHECKPOINT.md              # Current checkpoint
│   ├── PHASE_1_COMPLETE.md
│   ├── PHASE_2_COMPLETE.md
│   ├── PHASE_3_COMPLETE.md
│   ├── PHASE_4_COMPLETE.md
│   ├── PHASE_5_COMPLETE.md
│   ├── PHASE_6_COMPLETE.md               # ✅ Phase 6 complete
│   ├── ORCHESTRATOR_COMPLETE.md
│   └── ANDROID_PENTEST_SKILL_INTEGRATION.md
│
├── cli/                                  # 🖥️ CLI Interface (EMPTY - Phase 7)
│
├── config/                               # ⚙️ Configuration Files
│   ├── .mcp.json                         # MCP server config
│   ├── Claude_code_mcp.json              # Claude Code MCP
│   ├── claude_desktop_config.json        # Claude Desktop config
│   ├── docker-compose.yml                # Docker services
│   ├── build_node_mcp.sh                 # MCP build script
│   ├── setup_mcp.sh                      # MCP setup
│   ├── debug_mcp.sh                      # MCP debugging
│   ├── debug_fail_mcp.sh
│   ├── find_mcp.sh
│   ├── ghidra_mcp_bridge.log
│   └── apktool_mcp_server_workspace/
│
├── data/                                 # 📚 Data Storage (EMPTY - Phase 9)
│   ├── frida_scripts/                    # Frida scripts (empty - skill has them)
│   ├── hackerone_reports/                # HackerOne data (for RAG)
│   └── owasp/                            # OWASP data (for RAG)
│
├── docs/                                 # 📖 Documentation
│   ├── AGENTS.md                         # Agent specifications
│   ├── API_SPEC.md                       # API documentation
│   ├── ARCHITECTURE.md                   # System architecture
│   ├── DATABASE.md                       # Database schema
│   ├── EXPLOITATION.md                   # Exploitation guide
│   ├── FRONTEND.md                       # Frontend spec
│   ├── INSTALLATION.md                   # Setup guide
│   ├── MCP_REGISTRY.md                   # MCP tool registry
│   ├── PROMPTS.md                        # Prompt library spec
│   ├── REALTIME_FINDINGS.md              # Real-time findings spec
│   ├── REQUIREMENTS.md                   # Requirements
│   ├── TASKS.md                          # Task breakdown
│   ├── TEST_CASES.md                     # Test scenarios
│   └── phases/                           # (EMPTY - phase docs in root)
│
├── frontend/                             # 🎨 Web Frontend (EMPTY - Phase 7)
│
├── prompts/                              # 💬 LLM Prompt Templates
│   ├── agents/
│   │   ├── recon/
│   │   │   ├── analyze_manifest.txt
│   │   │   ├── discover_apis.txt
│   │   │   ├── prioritize_targets.txt
│   │   │   └── technology_fingerprint.txt
│   │   └── attack/
│   │       ├── assess_exploitability.txt
│   │       └── generate_dynamic_tests.txt
│   └── exploit/
│       ├── generate_poc.txt
│       └── generate_offline_guide.txt
│
├── storage/                              # 💾 Runtime Storage (EMPTY)
│   ├── apks/                             # Uploaded APKs
│   ├── evidence/                         # Exploit evidence
│   └── reports/                          # Generated reports
│
├── apktool_mcp_server_workspace/         # APKTool workspace
│
├── .env                                  # Environment variables
├── .env.example                          # Environment template
├── .gitignore
├── .mcp.json                             # Root MCP config
├── CLAUDE.md                             # Master instructions
├── docker-compose.yml                    # Docker services
├── env.example                           # Legacy env template
├── FILE_TREE.txt                         # File inventory
├── PHASE_6_FINAL_REVIEW.md               # Phase 6 review ✅
├── PHASE_6_REVIEW.md                     # Initial review
├── README.md                             # Project README
├── VERIFICATION.md                       # Verification checklist
└── PROJECT_STRUCTURE.md                  # This file

```

---

## Component Status Matrix

### Backend Components

| Component | Status | Files | Lines | Phase | Notes |
|-----------|--------|-------|-------|-------|-------|
| **Agents** | ✅ 75% | 4 | 3,450 | 3-5 | 3/4 agents (ReportAgent in Phase 7) |
| **API** | ✅ 100% | 7 | 1,200 | 1,6 | All endpoints + orchestrator wired |
| **Core** | ✅ 100% | 4 | 800 | 1 | Config, DB, Events, Security |
| **LLM** | ✅ 100% | 1 | 300 | 1 | Ollama client |
| **MCP** | ✅ 100% | 11 | 2,500 | 2 | 4 adapters + 4 wrappers |
| **Memory** | ✅ 100% | 1 | 400 | 4 | Context management |
| **Models** | ✅ 100% | 1 | 600 | 1 | 12 database tables |
| **Orchestrator** | ✅ 100% | 2 | 940 | 6 | State machine + MissionControl ✅ |
| **RAG** | ⏳ 80% | 3 | 900 | 9 | Implementation ready, data needed |
| **Schemas** | ✅ 100% | 2 | 500 | 1 | Pydantic models |
| **Services** | ✅ 100% | 1 | 400 | 5 | DecisionService |
| **Tests** | ⚠️ 60% | 8 | 1,500 | 3-5 | Agent tests exist, no orchestrator tests |

### Frontend Components

| Component | Status | Files | Phase | Notes |
|-----------|--------|-------|-------|-------|
| **Web UI** | ❌ 0% | 0 | 7 | Not started |
| **CLI** | ❌ 0% | 0 | 7 | Not started |

### Data & Documentation

| Component | Status | Files | Phase | Notes |
|-----------|--------|-------|-------|-------|
| **Prompts** | ⚠️ 40% | 8 | 1-6 | 8 prompts, need ~12 more |
| **Checkpoints** | ✅ 100% | 9 | All | Complete through Phase 6 |
| **Docs** | ✅ 90% | 13 | All | All specs written |
| **Data** | ❌ 0% | 0 | 9 | RAG data not populated |
| **Storage** | ✅ N/A | 0 | N/A | Runtime directories ready |

---

## File Breakdown by Category

### Python Backend (64 files)

**Agents (4 files, 3,450 lines):**
- base.py (300 lines) - BaseAgent abstract class
- recon.py (650 lines) - Static analysis, attack surface mapping
- attack.py (1,400 lines) - Vulnerability detection, exploitability assessment
- exploit.py (1,100 lines) - PoC generation, evidence collection (8 categories)

**API (7 files, 1,200 lines):**
- auth.py - JWT authentication
- devices.py - Device CRUD
- apks.py - APK upload/management
- scans.py - Scan CRUD + **POST /scans/{id}/start** ✅
- decisions.py - Decision Gate API ✅
- dependencies.py - DI helpers
- websocket.py - WebSocket event broadcasting

**Core (4 files, 800 lines):**
- config.py - Pydantic settings
- database.py - Async PostgreSQL
- events.py - EventEmitter
- security.py - JWT, bcrypt

**MCP (11 files, 2,500 lines):**
- Adapters: android.py, apktool.py, ghidra.py, mobsf.py
- Wrappers: frida_wrapper.py ✅, jadx_wrapper.py, nuclei_wrapper.py, semgrep_wrapper.py
- Infrastructure: base.py, registry.py, router.py

**Orchestrator (2 files, 940 lines):** ✅
- workflow.py (240 lines) - ScanState enum + ScanWorkflow state machine
- mission_control.py (700 lines) - Agent coordination, decision gate blocking

**Models (1 file, 600 lines):**
- models.py - 12 SQLAlchemy models (User, Team, APK, Device, Scan, Finding, etc.)

**Tests (8 files, 1,500 lines):**
- test_recon.py, test_attack.py, test_exploit.py
- test_decisions.py, test_health.py, test_mcp.py, test_rag.py
- conftest.py (fixtures)

**RAG (3 files, 900 lines):**
- embedder.py, qdrant_client.py, query.py

**Other (8 files):**
- main.py ✅ (MissionControl initialized)
- llm/client.py
- memory/manager.py
- services/decision.py
- schemas/schemas.py, schemas/websocket.py
- alembic/env.py
- alembic/versions/001_enhance_finding_fields.py

### Documentation (28 Markdown files)

**Root Level (6 files):**
- CLAUDE.md - Master instructions
- README.md - Project overview
- VERIFICATION.md - Verification checklist
- PHASE_6_REVIEW.md - Initial Phase 6 review
- PHASE_6_FINAL_REVIEW.md - Complete review ✅
- FILE_TREE.txt - File inventory

**Checkpoints (9 files):**
- LATEST_CHECKPOINT.md
- PHASE_1_COMPLETE.md through PHASE_6_COMPLETE.md
- ORCHESTRATOR_COMPLETE.md
- ANDROID_PENTEST_SKILL_INTEGRATION.md

**Docs (13 files):**
- AGENTS.md, API_SPEC.md, ARCHITECTURE.md, DATABASE.md
- EXPLOITATION.md, FRONTEND.md, INSTALLATION.md
- MCP_REGISTRY.md, PROMPTS.md, REALTIME_FINDINGS.md
- REQUIREMENTS.md, TASKS.md, TEST_CASES.md

### Prompts (8 .txt files)

**Recon Prompts (4):**
- analyze_manifest.txt
- discover_apis.txt
- prioritize_targets.txt
- technology_fingerprint.txt

**Attack Prompts (2):**
- assess_exploitability.txt
- generate_dynamic_tests.txt

**Exploit Prompts (2):**
- generate_poc.txt
- generate_offline_guide.txt

### Configuration (5 JSON + 2 YAML + 5 Shell)

**JSON:**
- .mcp.json (root)
- config/.mcp.json
- config/Claude_code_mcp.json
- config/claude_desktop_config.json
- .claude/settings.local.json

**YAML:**
- docker-compose.yml (root)
- config/docker-compose.yml

**Shell Scripts:**
- config/setup_mcp.sh
- config/build_node_mcp.sh
- config/debug_mcp.sh
- config/debug_fail_mcp.sh
- config/find_mcp.sh

---

## Integration Status

### ✅ COMPLETE Integrations

| Integration | Status | Version |
|-------------|--------|---------|
| **Orchestrator → FastAPI** | ✅ WIRED | v0.6.3 |
| **MissionControl Initialization** | ✅ main.py lifespan | v0.6.3 |
| **Scan Start Endpoint** | ✅ POST /scans/{id}/start | v0.6.3 |
| **Decision Gate Unblock** | ✅ POST /scans/{id}/decisions | v0.6.3 |
| **Frida Skill Integration** | ✅ frida_wrapper.py | v0.6.2 |
| **Exploit Categories** | ✅ 8/8 categories | v0.5.0 |
| **MCP Tool Layer** | ✅ 4 adapters + 4 wrappers | v0.2.0 |
| **Database** | ✅ PostgreSQL + Alembic | v0.1.0 |

### ⏳ PENDING Integrations (Phase 7+)

| Integration | Status | Target Phase |
|-------------|--------|--------------|
| **Frontend → Backend** | ❌ Not started | Phase 7 |
| **CLI → Backend** | ❌ Not started | Phase 7 |
| **RAG → Agents** | ⚠️ Code ready, no data | Phase 9 |
| **Pause/Resume/Cancel** | ❌ Backend ready, no API | Phase 8 |
| **Report Generation** | ❌ No ReportAgent | Phase 7 |

---

## Missing Components Analysis

### Phase 7 Deliverables (Not Started)

**Frontend (0 files):**
- React/Next.js web application
- Scan dashboard
- Decision UI
- Real-time findings view
- Report viewer

**CLI (0 files):**
- Command-line interface
- Scan submission
- Status monitoring
- Report export

**ReportAgent (0 files):**
- backend/app/agents/report.py
- Report generation logic
- Bug bounty format support
- Markdown/PDF export

### Phase 8 Deliverables (Deferred)

**Tests:**
- test_orchestrator.py (state machine tests)
- test_mission_control.py (coordination tests)
- test_integration.py (E2E workflow tests)

**API Endpoints:**
- POST /scans/{id}/pause
- POST /scans/{id}/resume
- POST /scans/{id}/cancel

### Phase 9 Deliverables (Empty)

**RAG Data:**
- data/hackerone_reports/*.json (0 files)
- data/owasp/*.md (0 files)
- Vector database population

**Additional Prompts:**
- prompts/exploit/* (need 12 more category-specific prompts)
- prompts/agents/report/* (report generation prompts)

---

## Git Status

**Current Branch:** master
**Latest Commit:** 970eb65
**Latest Tag:** v0.6.3

**Recent Commits:**
```
970eb65 docs: Update PHASE_6_FINAL_REVIEW - Mark all CRITICAL gaps as RESOLVED
ee274e1 feat(integration): Wire orchestrator to FastAPI - CRITICAL fixes
7077920 docs: Create comprehensive Phase 6 Final Review
... (63 more commits)
```

**Tags:**
```
v0.1.0 - Phase 1: Foundation
v0.2.0 - Phase 2: MCP Integration
v0.3.0 - Phase 3: Recon Agent
v0.4.0 - Phase 4: Attack Agent
v0.5.0 - Phase 5: Exploit Agent
v0.6.0 - Phase 6: Orchestrator Implementation
v0.6.1 - Skill Integration
v0.6.2 - Orchestrator Complete
v0.6.3 - Integration Wiring Complete ✅
```

---

## Next Steps: Phase 7

### Priority 1: Report Agent
1. Create `backend/app/agents/report.py`
2. Implement report generation logic
3. Add report templates
4. Integrate with orchestrator workflow

### Priority 2: Frontend
1. Initialize React/Next.js project in `frontend/`
2. Create scan dashboard
3. Implement decision UI
4. Add real-time WebSocket updates
5. Build report viewer

### Priority 3: CLI
1. Create CLI package in `cli/`
2. Implement scan submission
3. Add status monitoring
4. Build report export commands

**Estimated Timeline:** 2-3 weeks for Phase 7

---

## Summary

**Project Completeness: 70%**

- ✅ Backend API & Orchestration: 100%
- ✅ Agent Layer: 75% (3/4 agents)
- ✅ MCP Integration: 100%
- ⏳ Frontend: 0% (Phase 7)
- ⏳ CLI: 0% (Phase 7)
- ⏳ RAG: 80% (data needed)
- ⚠️ Testing: 60% (orchestrator tests needed)

**Ready for Phase 7:** ✅ YES

All CRITICAL backend components are complete and wired. The platform can execute full scan workflows from API → Orchestrator → Agents → Decision Gate → Exploitation. Frontend development can now begin with full backend support.

---

**Document Generated:** January 24, 2026
**Last Updated:** Phase 6 Complete (v0.6.3)
[text](data/hackerone_reports)