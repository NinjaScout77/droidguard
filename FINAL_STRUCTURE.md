# DroidGuard AI v2.0 - Final Clean Structure
Generated: Sat Jan 24 15:08:38 +04 2026

## Project Status
- Phase: 6 Complete (v0.6.4)
- Cleanup: ✅ Complete
- Tools: 90% Ready (10/10 required, 1 optional missing)
- Ready for Phase 7: ✅ YES

---

## Directory Tree

.
├── .claude
│   └── settings.local.json
├── backend
│   ├── alembic
│   │   ├── versions
│   │   │   └── 001_enhance_finding_fields.py
│   │   ├── env.py
│   │   └── script.py.mako
│   ├── app
│   │   ├── agents
│   │   │   ├── __init__.py
│   │   │   ├── attack.py
│   │   │   ├── base.py
│   │   │   ├── exploit.py
│   │   │   └── recon.py
│   │   ├── api
│   │   │   ├── __init__.py
│   │   │   ├── apks.py
│   │   │   ├── auth.py
│   │   │   ├── decisions.py
│   │   │   ├── dependencies.py
│   │   │   ├── devices.py
│   │   │   ├── scans.py
│   │   │   └── websocket.py
│   │   ├── core
│   │   │   ├── __init__.py
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── events.py
│   │   │   └── security.py
│   │   ├── llm
│   │   │   ├── __init__.py
│   │   │   └── client.py
│   │   ├── mcp
│   │   │   ├── adapters
│   │   │   ├── wrappers
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── registry.py
│   │   │   └── router.py
│   │   ├── memory
│   │   │   ├── __init__.py
│   │   │   └── manager.py
│   │   ├── models
│   │   │   ├── __init__.py
│   │   │   └── models.py
│   │   ├── orchestrator
│   │   │   ├── __init__.py
│   │   │   ├── mission_control.py
│   │   │   └── workflow.py
│   │   ├── rag
│   │   │   ├── __init__.py
│   │   │   ├── embedder.py
│   │   │   ├── qdrant_client.py
│   │   │   └── query.py
│   │   ├── schemas
│   │   │   ├── __init__.py
│   │   │   ├── schemas.py
│   │   │   └── websocket.py
│   │   ├── services
│   │   │   ├── __init__.py
│   │   │   └── decision.py
│   │   ├── __init__.py
│   │   └── main.py
│   ├── tests
│   │   ├── agents
│   │   │   ├── __init__.py
│   │   │   ├── test_attack.py
│   │   │   ├── test_exploit.py
│   │   │   └── test_recon.py
│   │   ├── __init__.py
│   │   ├── conftest.py
│   │   ├── test_decisions.py
│   │   ├── test_health.py
│   │   ├── test_mcp.py
│   │   └── test_rag.py
│   ├── README.md
│   ├── alembic.ini
│   └── requirements.txt
├── checkpoints
│   ├── ANDROID_PENTEST_SKILL_INTEGRATION.md
│   ├── LATEST_CHECKPOINT.md
│   ├── ORCHESTRATOR_COMPLETE.md
│   ├── PHASE_1_COMPLETE.md
│   ├── PHASE_2_COMPLETE.md
│   ├── PHASE_3_COMPLETE.md
│   ├── PHASE_4_COMPLETE.md
│   ├── PHASE_5_COMPLETE.md
│   └── PHASE_6_COMPLETE.md
├── cli
│   └── .gitkeep
├── config
│   ├── Claude_code_mcp.json
│   ├── build_node_mcp.sh
│   ├── claude_desktop_config.json
│   ├── debug_fail_mcp.sh
│   ├── debug_mcp.sh
│   ├── find_mcp.sh
│   ├── ghidra_mcp_bridge.log
│   └── setup_mcp.sh
├── data
│   ├── frida_scripts
│   │   └── .gitkeep
│   ├── hackerone_reports
│   │   └── .gitkeep
│   └── owasp
│       └── .gitkeep
├── docs
│   ├── AGENTS.md
│   ├── API_SPEC.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── EXPLOITATION.md
│   ├── FRONTEND.md
│   ├── INSTALLATION.md
│   ├── MCP_REGISTRY.md
│   ├── PROMPTS.md
│   ├── REALTIME_FINDINGS.md
│   ├── REQUIREMENTS.md
│   ├── TASKS.md
│   └── TEST_CASES.md
├── frontend
│   └── .gitkeep
├── prompts
│   ├── agents
│   │   ├── attack
│   │   │   ├── assess_exploitability.txt
│   │   │   └── generate_dynamic_tests.txt
│   │   └── recon
│   │       ├── analyze_manifest.txt
│   │       ├── discover_apis.txt
│   │       ├── prioritize_targets.txt
│   │       └── technology_fingerprint.txt
│   └── exploit
│       ├── generate_offline_guide.txt
│       └── generate_poc.txt
├── storage
│   ├── apks
│   │   └── .gitkeep
│   ├── evidence
│   │   └── .gitkeep
│   ├── reports
│   │   └── .gitkeep
│   └── temp
│       └── .gitkeep
├── .env
├── .env.example
├── .gitignore
├── .mcp.json
├── CLAUDE.md
├── FILE_TREE.txt
├── FINAL_STRUCTURE.md
├── PHASE_6_FINAL_REVIEW.md
├── PHASE_6_REVIEW.md
├── PROJECT_STRUCTURE.md
├── README.md
├── TOOLS_INVENTORY.md
├── VERIFICATION.md
└── docker-compose.yml

40 directories, 120 files

---

## File Counts

| File Type | Count |
|-----------|-------|
| Python files | 64 |
| Markdown files | 31 |
| JSON files | 4 |
| Text files | 10 |
| Shell scripts | 5 |
| Total files | 123 |

---

## Changes in v0.6.4

### Removed Files (Duplicates)
- config/docker-compose.yml (use root version)
- config/.mcp.json (use root version)
- env.example (use .env.example)
- apktool_mcp_server_workspace/ (misplaced)
- config/apktool_mcp_server_workspace/ (misplaced)
- docs/phases/ (empty)

### Added Files (.gitkeep placeholders)
- cli/.gitkeep
- frontend/.gitkeep
- data/frida_scripts/.gitkeep
- data/hackerone_reports/.gitkeep
- data/owasp/.gitkeep
- storage/apks/.gitkeep
- storage/evidence/.gitkeep
- storage/reports/.gitkeep
- storage/temp/.gitkeep

### Documentation Added
- TOOLS_INVENTORY.md (239 lines)
- PROJECT_STRUCTURE.md (524 lines)
- FINAL_STRUCTURE.md (this file)

