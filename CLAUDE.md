# CLAUDE.md - DroidGuard AI v2.0

## INSTRUCTIONS FOR CLAUDE CODE

This document is the **master instruction file** for building DroidGuard AI v2.0. Read this file FIRST before any other file. Follow instructions precisely without interpretation or assumption.

---

## PLATFORM & ENVIRONMENT

**Development Platform:** macOS (Apple Silicon)
**User MCP Skills Directory:** `/Users/pradeepsuvarna/.claude/skills/`
**Project Directory:** `/Users/pradeepsuvarna/Desktop/My_work/claude/v2-droidguard-ai/Droidv2/`

---

## VERIFIED MCP SERVERS (as of 2026-01-24)

These MCP servers are installed and their entry points verified:

| Server | Entry Point | Status |
|--------|-------------|--------|
| apktool | `apktool_mcp_server.py` | ✅ Working |
| ghidra | `ghidra_server.py` | ✅ Working |
| ghidra-laurie | `bridge_mcp_ghidra.py` | ✅ Working |
| apk-security | `CrossValidation_APKAnalysis.py` | ✅ Working |
| phone | `-m phone_mcp` (module) | ✅ Working |
| mobile | `lib/index.js` (built) | ✅ Working |
| android | `server.py` | ⚠️ Needs device |
| mobsf | `server.ts` (ts-node) | ⚠️ Needs API key |

## ANDROID-PENTEST SKILL INTEGRATION

**Skill Location:** `/Users/pradeepsuvarna/.claude/skills/android-pentest/`
**Status:** ✅ Integrated with DroidGuard AI v2.0

This skill provides pre-built capabilities that DroidGuard leverages:

### Pre-built Frida Scripts (in `/scripts/`)
- `ssl_pinning_bypass.js` - Universal SSL/TLS pinning bypass
- `root_bypass.js` - Root detection bypass
- `crypto_hooks.js` - Cryptographic operation monitoring
- `keystore_hooks.js` - Android Keystore monitoring
- `method_tracer.js` - Generic method tracing

### Integration Points
DroidGuard's MCP adapters integrate with the skill:

1. **`backend/app/mcp/wrappers/frida_wrapper.py`**
   - Uses skill's pre-built Frida scripts instead of creating from scratch
   - Provides methods: `bypass_ssl_pinning()`, `bypass_root_detection()`, `hook_crypto_operations()`, `hook_keystore()`

2. **`backend/app/mcp/adapters/android.py`**
   - Leverages skill's ADB command wrappers
   - Integrates skill's data extraction tools (databases, SharedPreferences, storage)
   - Uses skill's component testing capabilities (activities, services, providers)

3. **`backend/app/agents/exploit.py`**
   - NETWORK category: Uses `bypass_ssl()` for traffic interception
   - CRYPTO category: Uses `hook_crypto()` for crypto operation monitoring
   - AUTH category: Uses `hook_keystore()` for biometric/keystore analysis
   - API category: Uses component enumeration for attack surface mapping

### Benefits
- **No need to create Frida scripts from scratch** - Use battle-tested scripts
- **Reduced implementation time** - 8-10 hours saved on script development
- **Enhanced reliability** - Scripts proven in real-world pentests
- **Comprehensive coverage** - Full OWASP MASTG methodology support

### MCP Configuration
Location: `.mcp.json` in project root (already configured)

### MCP Wrappers to Create
Claude Code should create Python wrappers in `backend/app/mcp/wrappers/` for CLI tools:
- `frida_wrapper.py` - Wraps `frida` CLI
- `jadx_wrapper.py` - Wraps `jadx` CLI
- `semgrep_wrapper.py` - Wraps `semgrep` CLI
- `nuclei_wrapper.py` - Wraps `nuclei` CLI

### Pre-installed CLI Tools (verified paths)
```
frida    → /Users/pradeepsuvarna/.local/bin/frida
jadx     → /opt/homebrew/bin/jadx
apktool  → /opt/homebrew/bin/apktool
semgrep  → /opt/homebrew/bin/semgrep
nuclei   → /opt/homebrew/bin/nuclei
adb      → /opt/homebrew/bin/adb
ollama   → /usr/local/bin/ollama
```

---

## DOCKER SERVICES (Running)

Start with: `docker-compose up -d`

| Service | Container | Port | Connection |
|---------|-----------|------|------------|
| PostgreSQL | droidguard-postgres | 5432 | `postgresql+asyncpg://droidguard:droidguard_secret@localhost:5432/droidguard` |
| Redis | droidguard-redis | 6379 | `redis://localhost:6379/0` |
| MobSF | droidguard-mobsf | 8001 | `http://localhost:8001` |

Get MobSF API key: `docker exec droidguard-mobsf cat /home/mobsf/.MobSF/secret`

---

## LLM (Ollama)

- **URL:** `http://localhost:11434`
- **Model:** `qwen2.5-coder:7b`
- **Start:** `ollama serve`

---

## DEVELOPMENT SETUP

### Quick Start (Automated)

Run the setup script to automatically configure all components:

```bash
./setup_dev.sh
```

This script will:
1. Start Docker services (PostgreSQL, Redis, MobSF, Qdrant)
2. Create Python virtual environments for backend and CLI
3. Install all dependencies
4. Run database migrations
5. Install CLI package
6. Install frontend npm packages

### Manual Setup

If you prefer manual setup or need to set up individual components:

#### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:3000
```

#### CLI
```bash
cd cli
python3 -m venv venv
source venv/bin/activate
pip install -e .
droidguard --help
```

### Running Services

After setup, start services in separate terminals:

**Terminal 1 - Backend:**
```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

**Terminal 3 - CLI:**
```bash
cd cli
source venv/bin/activate
droidguard scan list
```

### Access Points
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs
- Frontend UI: http://localhost:3000
- MobSF: http://localhost:8001

### Troubleshooting

**macOS PEP 668 Error:**
If you see "externally-managed-environment" error, use virtual environments as shown above.

**Docker Services Not Running:**
```bash
docker compose up -d
docker compose ps
```

**Database Connection Failed:**
Ensure PostgreSQL is ready:
```bash
docker exec droidguard-postgres pg_isready -U droidguard
```

**MobSF/Qdrant "Unhealthy" Status:**
Both services are working if they respond to requests. The healthcheck paths in docker-compose.yml may be incorrect but services are functional:
- MobSF: `curl http://localhost:8001/` (returns 401 - requires API key)
- Qdrant: `curl http://localhost:6333/` (returns version info)

---

## CRITICAL: HOW TO USE THIS DOCUMENTATION

### Step 1: Check for Existing Progress
```bash
# ALWAYS run this first
ls -la checkpoints/
cat checkpoints/LATEST_CHECKPOINT.md 2>/dev/null || echo "NO CHECKPOINT - START FROM PHASE 1"
```

### Step 2: Identify Current Phase
- If `LATEST_CHECKPOINT.md` exists, read it to determine:
  - Last completed phase
  - Last completed task
  - Any pending items
  - Resume point

### Step 3: Execute Tasks in Order
- Read the phase document for current phase
- Execute tasks sequentially
- Do NOT skip tasks
- Do NOT parallelize unless explicitly stated

### Step 4: Create Checkpoint After Each Phase
```bash
# After completing Phase X
cp checkpoints/PHASE_X_COMPLETE.md checkpoints/LATEST_CHECKPOINT.md
```

---

## PROJECT OVERVIEW

### What We Are Building
DroidGuard AI v2.0 is an **agentic, multi-agent Android security testing platform** that:
- Autonomously discovers vulnerabilities in Android APKs, APIs, and native binaries
- Uses specialized agents with intelligent handoffs
- Supports multiple autonomy levels (manual → semi-auto → full-auto)
- Provides pre-exploitation user approval gate
- Generates bug-bounty-ready reports

### Core Principles
1. **User Control**: User always has final say on exploitation
2. **Non-Aggressive**: Only safe, basic exploitation techniques automated
3. **Transparent**: Full audit trail of all actions
4. **Resumable**: Can recover from any interruption
5. **Enterprise-Grade**: Production-ready, secure, scalable

---

## DOCUMENTATION INDEX

Read these documents in order. Each document is self-contained for its phase.

| Document | Purpose | When to Read |
|----------|---------|--------------|
| `CLAUDE.md` (this file) | Master instructions | ALWAYS FIRST |
| `docs/ARCHITECTURE.md` | System design | Before any coding |
| `docs/AGENTS.md` | Agent specifications | Before agent implementation |
| `docs/DATABASE.md` | Data models | Before backend coding |
| `docs/API_SPEC.md` | REST/WebSocket API | Before API coding |
| `docs/MCP_REGISTRY.md` | Tool integrations | Before MCP coding |
| `docs/PROMPTS.md` | LLM prompt library | Before LLM coding |
| `docs/WORKFLOWS.md` | Scan workflows | Before orchestration coding |
| `docs/FRONTEND.md` | UI specification | Before frontend coding |
| `docs/phases/PHASE_*.md` | Phase-specific tasks | During that phase |

---

## PHASE OVERVIEW

| Phase | Name | Duration | Key Deliverables |
|-------|------|----------|------------------|
| **1** | Foundation | Week 1-2 | Project setup, DB, Auth, Core API |
| **2** | MCP Integration | Week 3-4 | All MCP adapters, Tool router |
| **3** | Recon Agent | Week 5 | Static analysis, Attack surface |
| **4** | Attack Agent | Week 6-7 | Detection tests, Dynamic analysis |
| **5** | Exploit Agent | Week 8 | PoC generation, Evidence collection |
| **6** | Report Agent | Week 9 | Report generation, Export |
| **7** | Orchestration | Week 10 | Agent coordination, Handoffs |
| **8** | Frontend | Week 11-12 | Web UI, CLI |
| **9** | RAG Integration | Week 13-14 | Knowledge base, Learning |
| **10** | Testing & Polish | Week 15-16 | E2E tests, Documentation |

---

## ENVIRONMENT SETUP

### Required Software
```yaml
Runtime:
  - Python: 3.11+
  - Node.js: 20+
  - Docker: 24+
  - Docker Compose: 2.20+

Android Tools:
  - ADB: Latest
  - Android SDK: API 30+
  - scrcpy: 2.0+

Security Tools:
  - Frida: 16+
  - apktool: 2.9+
  - jadx: 1.4+
  - Ghidra: 11+ (optional, for binary analysis)

LLM:
  - Ollama: Latest
  - Model: qwen2.5-coder:7b (minimum) or qwen2.5-coder:14b (recommended)
```

### Environment Variables
```env
# Database
DATABASE_URL=postgresql+asyncpg://droidguard:secret@localhost:5432/droidguard

# LLM
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5-coder:7b
LLM_TIMEOUT=120
LLM_MAX_TOKENS=8192

# Security Tools
MOBSF_URL=http://localhost:8001
MOBSF_API_KEY=

# Auth
JWT_SECRET=generate_with_openssl_rand_hex_32
JWT_EXPIRY_HOURS=24

# RAG (Phase 9)
RAG_ENABLED=false
QDRANT_HOST=localhost
QDRANT_PORT=6333

# Feature Flags
EXPLOITATION_ENABLED=true
API_TESTING_ENABLED=true
BINARY_ANALYSIS_ENABLED=false
```

---

## PROJECT STRUCTURE

```
droidguard-ai-v2/
├── CLAUDE.md                    # THIS FILE - Master instructions
├── checkpoints/                 # Progress tracking (auto-generated)
│   ├── LATEST_CHECKPOINT.md
│   ├── PHASE_1_COMPLETE.md
│   └── ...
├── docs/                        # All specifications
│   ├── ARCHITECTURE.md
│   ├── AGENTS.md
│   ├── DATABASE.md
│   ├── API_SPEC.md
│   ├── MCP_REGISTRY.md
│   ├── PROMPTS.md
│   ├── WORKFLOWS.md
│   ├── FRONTEND.md
│   └── phases/
│       ├── PHASE_1_FOUNDATION.md
│       ├── PHASE_2_MCP.md
│       └── ...
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/               # Config, DB, Security
│   │   ├── models/             # SQLAlchemy models
│   │   ├── schemas/            # Pydantic schemas
│   │   ├── api/                # Route handlers
│   │   ├── agents/             # Agent implementations
│   │   │   ├── base.py
│   │   │   ├── recon.py
│   │   │   ├── attack.py
│   │   │   ├── exploit.py
│   │   │   └── report.py
│   │   ├── orchestrator/       # Agent coordination
│   │   ├── mcp/                # MCP adapters
│   │   ├── llm/                # LLM client + prompts
│   │   ├── memory/             # Context management
│   │   └── rag/                # RAG system (Phase 9)
│   ├── tests/
│   ├── alembic/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   └── package.json
├── cli/                        # CLI interface
├── prompts/                    # LLM prompt templates
├── frida_scripts/              # Pre-built Frida scripts
└── docker-compose.yml
```

---

## CODING STANDARDS

### Python
```python
# Formatter: Black (line-length=100)
# Linter: Ruff
# Type hints: REQUIRED on all functions
# Docstrings: Google style, REQUIRED on public functions

# Example:
async def analyze_manifest(manifest_xml: str) -> ManifestAnalysis:
    """Analyze AndroidManifest.xml for security issues.
    
    Args:
        manifest_xml: Raw XML content of AndroidManifest.xml
        
    Returns:
        ManifestAnalysis containing exported components, permissions, and risks.
        
    Raises:
        ManifestParseError: If XML is malformed.
    """
    pass
```

### TypeScript
```typescript
// Formatter: Prettier
// Linter: ESLint with strict config
// Types: Strict mode, no any

// Example:
interface Finding {
  id: string;
  title: string;
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info';
  // ... all fields typed
}
```

### Git Commits
```
type(scope): description

Types: feat, fix, refactor, docs, test, chore
Scope: agent, api, mcp, frontend, etc.

Example: feat(recon-agent): implement manifest analysis
```

---

## ERROR HANDLING

### If Task Fails
1. Log the error with full context
2. Check if it's a recoverable error (network, timeout)
3. If recoverable: retry up to 3 times with exponential backoff
4. If not recoverable: stop, document in checkpoint, request human review

### If Context Limit Reached
1. Save current state to checkpoint
2. Document exactly where processing stopped
3. List remaining tasks
4. On resume: load checkpoint, continue from last task

### If Ambiguity Found
1. Do NOT guess or interpret
2. Document the ambiguity in checkpoint
3. List possible interpretations
4. Request clarification before proceeding

---

## VALIDATION REQUIREMENTS

### After Each File Creation
```bash
# Python files
python -m py_compile <file>
ruff check <file>

# TypeScript files
npx tsc --noEmit

# SQL/Alembic
alembic check
```

### After Each Phase
1. All tests pass
2. No linting errors
3. Documentation updated
4. Checkpoint created

---

## RESUME INSTRUCTIONS

If you are resuming from an interruption:

1. Read `checkpoints/LATEST_CHECKPOINT.md`
2. Identify the last completed task
3. Read the phase document for the current phase
4. Continue from the next task after the last completed one
5. Do NOT re-execute completed tasks

---

## START HERE

If this is a fresh start (no checkpoints):
1. Proceed to `docs/ARCHITECTURE.md` - read completely
2. Then proceed to `docs/phases/PHASE_1_FOUNDATION.md`
3. Execute Phase 1 tasks in order

If resuming:
1. Read `checkpoints/LATEST_CHECKPOINT.md`
2. Continue from indicated resume point