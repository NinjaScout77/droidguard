# DroidGuard AI v2.0 - Implementation Tasks

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: All specification documents
```

---

## IMPLEMENTATION OVERVIEW

| Phase | Name | Duration | Key Deliverables |
|-------|------|----------|------------------|
| 1 | Foundation | Week 1-2 | Project setup, DB, Auth, Core API |
| 2 | MCP Integration | Week 3-4 | Tool adapters, Router |
| 3 | Recon Agent | Week 5 | Static analysis, Attack surface |
| 4 | Attack Agent | Week 6-7 | Detection tests, Exploitability |
| 5 | User Decision Gate | Week 8 | Approval flow (CRITICAL) |
| 6 | Exploit Agent | Week 9 | PoC generation, Offline guides |
| 7 | Report Agent | Week 10 | Report generation |
| 8 | Orchestration | Week 11 | Agent coordination, Memory |
| 9 | Frontend | Week 12-13 | Web UI, CLI |
| 10 | RAG Integration | Week 14-15 | Knowledge base (optional) |
| 11 | Testing & Polish | Week 16 | E2E tests, Documentation |

**Total: 16 weeks / ~640 hours**

---

## PHASE 1: FOUNDATION (Week 1-2)

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 1.1 | Project scaffolding | 2 | None | Directory structure |
| 1.2 | Python dependencies | 1 | 1.1 | requirements.txt |
| 1.3 | Environment config | 2 | 1.1 | .env.example, core/config.py |
| 1.4 | Database setup | 2 | 1.3 | core/database.py |
| 1.5 | SQLAlchemy models | 4 | 1.4 | models/models.py |
| 1.6 | Alembic migrations | 2 | 1.5 | alembic/ |
| 1.7 | Security module | 3 | 1.3 | core/security.py |
| 1.8 | Pydantic schemas | 4 | 1.5 | schemas/schemas.py |
| 1.9 | FastAPI app | 2 | 1.8 | main.py |
| 1.10 | Auth API | 4 | 1.7, 1.9 | api/auth.py |
| 1.11 | Device API | 4 | 1.9 | api/devices.py |
| 1.12 | APK API | 4 | 1.9 | api/apks.py |
| 1.13 | Docker Compose | 3 | 1.4 | docker-compose.yml |
| 1.14 | Unit tests setup | 2 | 1.9 | tests/conftest.py |

**Phase 1 Total: 39 hours**

### Checkpoint: PHASE_1_COMPLETE.md
```markdown
# Phase 1 Checkpoint

## Completed
- [x] Project structure created
- [x] Database models defined
- [x] Auth endpoints working
- [x] Device/APK basic CRUD
- [x] Docker environment running

## Verification
- [ ] `pytest tests/` passes
- [ ] `/health` returns 200
- [ ] Can register/login user
- [ ] Can upload APK

## Next: Phase 2 - MCP Integration
```

---

## PHASE 2: MCP INTEGRATION (Week 3-4)

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 2.1 | Base MCP adapter | 4 | 1.9 | mcp/base.py |
| 2.2 | Tool router | 6 | 2.1 | mcp/router.py |
| 2.3 | android-mcp adapter | 4 | 2.1 | mcp/adapters/android.py |
| 2.4 | mobsf-mcp adapter | 4 | 2.1 | mcp/adapters/mobsf.py |
| 2.5 | apktool-mcp adapter | 3 | 2.1 | mcp/adapters/apktool.py |
| 2.6 | jadx-mcp adapter | 3 | 2.1 | mcp/adapters/jadx.py |
| 2.7 | frida-mcp adapter | 6 | 2.1 | mcp/adapters/frida.py |
| 2.8 | burp-mcp adapter | 4 | 2.1 | mcp/adapters/burp.py |
| 2.9 | ghidra-mcp adapter | 4 | 2.1 | mcp/adapters/ghidra.py |
| 2.10 | Frida scripts | 6 | None | frida_scripts/*.js |
| 2.11 | MCP API endpoints | 3 | 2.2 | api/tools.py |
| 2.12 | Integration tests | 4 | 2.3-2.9 | tests/mcp/ |

**Phase 2 Total: 51 hours**

### Checkpoint: PHASE_2_COMPLETE.md

---

## PHASE 3: RECON AGENT (Week 5)

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 3.1 | Base agent class | 6 | 2.2 | agents/base.py |
| 3.2 | Event emitter | 3 | 3.1 | core/events.py |
| 3.3 | Recon agent core | 8 | 3.1 | agents/recon.py |
| 3.4 | Manifest analyzer | 4 | 3.3 | agents/recon/manifest.py |
| 3.5 | Code analyzer | 4 | 3.3 | agents/recon/code.py |
| 3.6 | Tech fingerprinter | 3 | 3.3 | agents/recon/fingerprint.py |
| 3.7 | API discoverer | 4 | 3.3 | agents/recon/api_discovery.py |
| 3.8 | Binary analyzer | 4 | 3.3 | agents/recon/binary.py |
| 3.9 | Attack surface builder | 4 | 3.4-3.8 | agents/recon/surface.py |
| 3.10 | Recon prompts | 3 | None | prompts/agents/recon/*.txt |
| 3.11 | Unit tests | 4 | 3.3 | tests/agents/test_recon.py |

**Phase 3 Total: 47 hours**

---

## PHASE 4: ATTACK AGENT (Week 6-7)

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 4.1 | Attack agent core | 8 | 3.1 | agents/attack.py |
| 4.2 | Test case registry | 4 | 4.1 | agents/attack/registry.py |
| 4.3 | Test executor | 6 | 4.2 | agents/attack/executor.py |
| 4.4 | STORAGE tests | 6 | 4.3 | agents/attack/tests/storage.py |
| 4.5 | PLATFORM tests | 6 | 4.3 | agents/attack/tests/platform.py |
| 4.6 | NETWORK tests | 4 | 4.3 | agents/attack/tests/network.py |
| 4.7 | CRYPTO tests | 4 | 4.3 | agents/attack/tests/crypto.py |
| 4.8 | AUTH tests | 4 | 4.3 | agents/attack/tests/auth.py |
| 4.9 | API tests | 6 | 4.3 | agents/attack/tests/api.py |
| 4.10 | Dynamic test generator | 6 | 4.1 | agents/attack/dynamic.py |
| 4.11 | Exploitability assessor | 4 | 4.1 | agents/attack/exploitability.py |
| 4.12 | Finding deduplicator | 3 | 4.1 | agents/attack/dedup.py |
| 4.13 | Attack prompts | 3 | None | prompts/agents/attack/*.txt |
| 4.14 | Unit tests | 6 | 4.1 | tests/agents/test_attack.py |

**Phase 4 Total: 70 hours**

---

## PHASE 5: USER DECISION GATE (Week 8)

**CRITICAL PHASE - This is the mandatory approval step**

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 5.1 | Decision service | 6 | 4.1 | services/decision.py |
| 5.2 | Decision API endpoints | 4 | 5.1 | api/decisions.py |
| 5.3 | WebSocket decision events | 4 | 5.1 | api/websocket.py |
| 5.4 | Decision timeout handler | 3 | 5.1 | services/decision.py |
| 5.5 | Bulk decision logic | 3 | 5.1 | services/decision.py |
| 5.6 | Decision persistence | 2 | 5.1 | Update models |
| 5.7 | Integration with orchestrator | 4 | 5.1 | orchestrator/mission.py |
| 5.8 | Unit tests | 4 | 5.1 | tests/test_decisions.py |

**Phase 5 Total: 30 hours**

### Checkpoint: PHASE_5_COMPLETE.md
```markdown
# Phase 5 Checkpoint - USER DECISION GATE

## CRITICAL VERIFICATION
- [ ] Scan STOPS after detection phase
- [ ] All findings presented to user
- [ ] User can select Skip/Simple PoC/Offline Guide per finding
- [ ] Bulk actions work correctly
- [ ] Timeout triggers default (skip all)
- [ ] Scan ONLY proceeds after explicit user action

## API Verification
- [ ] GET /scans/{id}/decisions returns pending decisions
- [ ] POST /scans/{id}/decisions accepts decisions
- [ ] WebSocket emits user_decision_required event

## Next: Phase 6 - Exploit Agent
```

---

## PHASE 6: EXPLOIT AGENT (Week 9)

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 6.1 | Exploit agent core | 8 | 5.7 | agents/exploit.py |
| 6.2 | Tier classification | 4 | 6.1 | agents/exploit/tiers.py |
| 6.3 | Simple PoC generator | 8 | 6.1 | agents/exploit/poc.py |
| 6.4 | PoC executor | 6 | 6.3 | agents/exploit/executor.py |
| 6.5 | Evidence collector | 6 | 6.4 | agents/exploit/evidence.py |
| 6.6 | Offline guide generator | 6 | 6.1 | agents/exploit/guides.py |
| 6.7 | Safety constraints | 3 | 6.4 | agents/exploit/safety.py |
| 6.8 | Exploit prompts | 3 | None | prompts/agents/exploit/*.txt |
| 6.9 | Unit tests | 6 | 6.1 | tests/agents/test_exploit.py |

**Phase 6 Total: 50 hours**

---

## PHASE 7: REPORT AGENT (Week 10)

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 7.1 | Report agent core | 6 | 3.1 | agents/report.py |
| 7.2 | CVSS calculator | 4 | 7.1 | agents/report/cvss.py |
| 7.3 | Walkthrough generator | 6 | 7.1 | agents/report/walkthroughs.py |
| 7.4 | Remediation generator | 4 | 7.1 | agents/report/remediation.py |
| 7.5 | Markdown formatter | 4 | 7.1 | agents/report/formats/markdown.py |
| 7.6 | PDF formatter | 4 | 7.1 | agents/report/formats/pdf.py |
| 7.7 | HTML formatter | 3 | 7.1 | agents/report/formats/html.py |
| 7.8 | SARIF formatter | 3 | 7.1 | agents/report/formats/sarif.py |
| 7.9 | Report API endpoints | 3 | 7.5-7.8 | api/reports.py |
| 7.10 | Report prompts | 3 | None | prompts/agents/report/*.txt |
| 7.11 | Unit tests | 4 | 7.1 | tests/agents/test_report.py |

**Phase 7 Total: 44 hours**

---

## PHASE 8: ORCHESTRATION (Week 11)

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 8.1 | Mission control | 8 | 6.1, 7.1 | orchestrator/mission.py |
| 8.2 | Agent lifecycle manager | 6 | 8.1 | orchestrator/lifecycle.py |
| 8.3 | Handoff manager | 4 | 8.1 | orchestrator/handoff.py |
| 8.4 | Memory manager | 8 | 3.1 | memory/manager.py |
| 8.5 | Context compression | 4 | 8.4 | memory/compression.py |
| 8.6 | Session memory (Redis) | 4 | 8.4 | memory/session.py |
| 8.7 | LLM client | 6 | None | llm/client.py |
| 8.8 | Prompt manager | 3 | 8.7 | llm/prompts.py |
| 8.9 | Scan API updates | 4 | 8.1 | api/scans.py |
| 8.10 | WebSocket events | 4 | 8.1 | api/websocket.py |
| 8.11 | Audit logging | 4 | 8.1 | services/audit.py |
| 8.12 | Rate limiting | 3 | 8.1 | core/ratelimit.py |
| 8.13 | Integration tests | 6 | 8.1 | tests/integration/ |

**Phase 8 Total: 64 hours**

---

## PHASE 9: FRONTEND (Week 12-13)

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 9.1 | Project setup (Vite/React) | 2 | None | frontend/ |
| 9.2 | UI components (shadcn) | 4 | 9.1 | components/ui/ |
| 9.3 | Auth store + pages | 6 | 9.1 | stores/, pages/auth/ |
| 9.4 | Layout components | 4 | 9.2 | components/layout/ |
| 9.5 | Dashboard page | 4 | 9.4 | pages/Dashboard.tsx |
| 9.6 | Device pages | 6 | 9.4 | pages/devices/ |
| 9.7 | Device stream component | 6 | 9.6 | components/DeviceStream.tsx |
| 9.8 | New scan wizard | 8 | 9.4 | pages/scans/NewScanWizard.tsx |
| 9.9 | Scan progress page | 6 | 9.4 | pages/scans/ScanDetail.tsx |
| 9.10 | **Decision gate page** | 10 | 9.4 | pages/scans/DecisionGate.tsx |
| 9.11 | Findings pages | 6 | 9.4 | pages/findings/ |
| 9.12 | Report pages | 4 | 9.4 | pages/reports/ |
| 9.13 | WebSocket hooks | 4 | 9.9 | hooks/useScanWebSocket.ts |
| 9.14 | API service | 3 | 9.3 | services/api.ts |
| 9.15 | CLI tool | 8 | 8.9 | cli/droidguard.py |

**Phase 9 Total: 81 hours**

---

## PHASE 10: RAG INTEGRATION (Week 14-15)

**Optional - Can be skipped for MVP**

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 10.1 | Qdrant setup | 3 | None | docker-compose.yml |
| 10.2 | RAG config | 2 | 10.1 | rag/config.py |
| 10.3 | Vector DB client | 4 | 10.1 | rag/client.py |
| 10.4 | Embedding service | 4 | 10.3 | rag/embedder.py |
| 10.5 | Query engine | 6 | 10.4 | rag/query.py |
| 10.6 | HackerOne parser | 6 | 10.5 | rag/ingestion/hackerone.py |
| 10.7 | Chunker | 4 | 10.6 | rag/ingestion/chunker.py |
| 10.8 | Ingestion pipeline | 4 | 10.7 | rag/ingestion/pipeline.py |
| 10.9 | Finding enhancer | 6 | 10.5 | rag/integrations/enhancer.py |
| 10.10 | RAG API endpoints | 3 | 10.5 | api/rag.py |
| 10.11 | Feature flag wiring | 3 | 10.9 | Update agents |

**Phase 10 Total: 45 hours**

---

## PHASE 11: TESTING & POLISH (Week 16)

### Tasks

| ID | Task | Hours | Dependencies | Files |
|----|------|-------|--------------|-------|
| 11.1 | E2E test suite | 12 | All | tests/e2e/ |
| 11.2 | Performance testing | 4 | 11.1 | tests/performance/ |
| 11.3 | Security audit | 6 | 11.1 | - |
| 11.4 | Documentation review | 4 | All | docs/ |
| 11.5 | README updates | 2 | 11.4 | README.md |
| 11.6 | Deployment guide | 4 | All | docs/DEPLOYMENT.md |
| 11.7 | Bug fixes | 8 | 11.1-11.3 | Various |
| 11.8 | Final checkpoint | 2 | 11.7 | RELEASE.md |

**Phase 11 Total: 42 hours**

---

## TOTAL HOURS SUMMARY

| Phase | Hours |
|-------|-------|
| 1. Foundation | 39 |
| 2. MCP Integration | 51 |
| 3. Recon Agent | 47 |
| 4. Attack Agent | 70 |
| 5. User Decision Gate | 30 |
| 6. Exploit Agent | 50 |
| 7. Report Agent | 44 |
| 8. Orchestration | 64 |
| 9. Frontend | 81 |
| 10. RAG Integration | 45 |
| 11. Testing & Polish | 42 |
| **TOTAL** | **563 hours** |

---

## CRITICAL PATH

The following tasks are on the critical path and should be prioritized:

1. **Phase 1** → Foundation must be complete before anything else
2. **Phase 2** → MCP tools required for agents
3. **Phase 3 + 4** → Recon and Attack agents are core
4. **Phase 5** → USER DECISION GATE is MANDATORY
5. **Phase 6** → Exploit agent depends on decisions
6. **Phase 8** → Orchestration ties everything together
7. **Phase 9.10** → Decision gate UI is CRITICAL

---

## CHECKPOINT FILE TEMPLATE

```markdown
# Phase X Checkpoint

## Status: COMPLETE | IN_PROGRESS | BLOCKED
## Completed At: YYYY-MM-DDTHH:MM:SSZ

## Completed Tasks
- [x] Task 1
- [x] Task 2
- [ ] Task 3 (in progress)

## Files Created
- path/to/file1.py
- path/to/file2.py

## Tests Status
- Unit tests: PASS/FAIL
- Integration tests: PASS/FAIL

## Decisions Made
- Decision 1: Reason
- Decision 2: Reason

## Blockers/Issues
- Issue 1: Description
- Issue 2: Description

## Next Phase
Proceed to Phase X+1: [Name]
Read: docs/phases/PHASE_X+1_*.md
```
