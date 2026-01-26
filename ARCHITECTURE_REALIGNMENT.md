# Architecture Realignment - DroidGuard AI v2.0

**Date**: 2026-01-25
**Purpose**: Re-establish context and verify architectural understanding

---

## CONFIRMED: System Architecture

### Core Design Principles ✅

1. **Agentic Multi-Agent System**
   - 4 specialized agents: Recon → Attack → Exploit → Report
   - Each agent is autonomous with specialized tools
   - Agents communicate via structured handoffs
   - MissionControl orchestrates the workflow

2. **User Control via Decision Gate**
   - Blocking mechanism before exploitation phase
   - User reviews findings and approves/denies each exploit
   - Three decision types: SKIP, SIMPLE_POC, OFFLINE_GUIDE
   - Timeout defaults to SKIP (safety first)

3. **MCP Tool Integration**
   - Tool Router abstracts tool selection
   - Multiple MCP servers provide capabilities:
     - apktool-mcp: APK extraction/rebuild
     - ghidra-mcp: Binary analysis
     - mobile-mcp / android-mcp: Device interaction
     - mobsf-mcp: Static analysis
     - frida (wrapper): Dynamic instrumentation
   - Agents call tools via: `await self.tools.call(tool=..., method=..., params=...)`

4. **LLM-Powered Intelligence**
   - Ollama (qwen2.5-coder:7b) for reasoning
   - Structured prompts in `prompts/` directory
   - JSON-mode responses for structured data
   - Used for: prioritization, exploitation reasoning, report generation

---

## Architecture Layers

### Layer 1: Client Layer
```
┌────────────────────────────────────────────────────┐
│  Web UI (React+TS)  │  CLI (Python)  │  REST API  │
└────────────────┬───────────────────────────────────┘
                 │ HTTP/WebSocket
                 ▼
```

**Status**:
- ✅ Web UI: Implemented (Next.js 14, TypeScript, React Query, Socket.IO)
- ✅ CLI: Implemented (Python Click, Rich formatting, WebSocket progress)
- ✅ REST API: FastAPI with JWT auth, rate limiting

---

### Layer 2: API Gateway (FastAPI)
```
┌──────────────────────────────────────────────┐
│  FastAPI Application                         │
│  ├── /api/v1/auth     - Authentication       │
│  ├── /api/v1/scans    - Scan management      │
│  ├── /api/v1/findings - Findings             │
│  ├── /api/v1/devices  - Device mgmt          │
│  ├── /api/v1/apks     - APK uploads          │
│  ├── /api/v1/decisions - Decision gate       │
│  └── /ws/scan/{id}    - Real-time updates    │
└──────────────────────────────────────────────┘
```

**Status**:
- ✅ Routes registered in `backend/app/main.py`
- ⚠️ Some endpoints incomplete (expected for Phase 8 TDD)
- ✅ WebSocket events system implemented

**Key Files**:
- `backend/app/main.py` - Application entry point
- `backend/app/api/` - Route handlers
- `backend/app/core/events.py` - WebSocket event system

---

### Layer 3: Orchestration Layer

```
┌──────────────────────────────────────────────────────────────┐
│                    MISSION CONTROL                           │
│  ├── Receives scan requests                                  │
│  ├── Manages agent lifecycle                                 │
│  ├── Coordinates handoffs                                    │
│  ├── Enforces decision gates                                 │
│  └── Maintains scan state                                    │
└───────────────┬──────────────────────────────────────────────┘
                │
     ┌──────────┼──────────┐
     ▼          ▼          ▼
  ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐
  │RECON│──▶│ATTACK│──▶│EXPLOIT│──▶│REPORT│
  └─────┘   └─────┘   └─────┘   └─────┘
```

**Status**: ✅ Implemented

**Key Components**:

#### MissionControl (`backend/app/orchestrator/mission_control.py`)
```python
class MissionControl:
    async def start_scan(scan_id) -> None
        # Initialize scan tracking
        # Transition to RECON state

    async def _transition_to_state(scan_id, new_state) -> None
        # Validate transition
        # Update database
        # Emit WebSocket events
        # Execute state-specific logic

    async def _execute_agent(scan_id, state) -> None
        # Instantiate agent (Recon/Attack/Exploit/Report)
        # Execute agent
        # Handle result and handoff
        # Transition to next state

    async def _handle_decision_gate(scan_id) -> None
        # Block execution
        # Wait for user decisions (with timeout)
        # Apply decisions to findings
        # Continue to EXPLOIT phase
```

#### Workflow State Machine (`backend/app/orchestrator/workflow.py`)
```python
class ScanState(Enum):
    PENDING = "pending"
    INITIALIZING = "initializing"
    RECON = "recon"
    ATTACK = "attack"
    DECISION_GATE = "decision_gate"  # <-- BLOCKING STATE
    EXPLOIT = "exploit"
    REPORT = "report"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ScanWorkflow:
    @staticmethod
    def is_valid_transition(from_state, to_state) -> bool
        # Enforce valid state transitions

    @staticmethod
    def get_agent_for_state(state) -> AgentType
        # Map state to agent type
```

**Flow**:
1. User creates scan → PENDING
2. User starts scan → INITIALIZING → RECON
3. Recon Agent executes → ATTACK
4. Attack Agent executes → DECISION_GATE (BLOCKS!)
5. User reviews findings, makes decisions → EXPLOIT
6. Exploit Agent executes → REPORT
7. Report Agent generates report → COMPLETED

---

### Layer 4: Agent Layer

#### Base Agent Structure (`backend/app/agents/base.py`)

```python
class BaseAgent(ABC):
    def __init__(
        agent_type: AgentType,
        scan_id: UUID,
        config: AgentConfig,
        llm_client: LLMClient,        # Ollama interface
        memory_manager: MemoryManager, # Context management
        tool_router: ToolRouter,      # MCP tools
        event_emitter: EventEmitter   # WebSocket events
    )

    async def initialize(initial_context: Dict) -> None
        # Agent-specific initialization

    async def execute() -> AgentResult
        # Main execution logic
        # Returns: findings, handoff, metrics

    async def create_handoff(to_agent, context) -> Handoff
        # Create structured handoff to next agent
```

#### Agent Types

**1. Recon Agent** (`backend/app/agents/recon.py`)
```python
class ReconAgent(BaseAgent):
    """Attack surface mapping"""

    async def _execute() -> AgentResult:
        # 1. Extract APK (apktool-mcp)
        # 2. Analyze manifest
        # 3. Run static analysis (mobsf-mcp)
        # 4. Decompile code (jadx wrapper)
        # 5. Fingerprint technologies (LLM)
        # 6. Discover API endpoints
        # 7. Analyze native binaries (ghidra-mcp if enabled)
        # 8. Build attack surface document
        # 9. Prioritize targets (LLM)
        # 10. Create handoff to Attack Agent

    # Returns: AttackSurfaceDocument
```

**2. Attack Agent** (`backend/app/agents/attack.py`)
```python
class AttackAgent(BaseAgent):
    """Vulnerability detection"""

    async def _execute() -> AgentResult:
        # For each category (STORAGE, NETWORK, CRYPTO, etc.):
        #   1. Run static tests (semgrep, nuclei)
        #   2. Generate dynamic tests (LLM)
        #   3. Execute dynamic tests (android-mcp, frida)
        #   4. Collect evidence
        #   5. Assess exploitability (LLM)
        #   6. Create findings
        # 7. Create handoff to Exploit Agent

    # Returns: List[Finding]
```

**3. Exploit Agent** (`backend/app/agents/exploit.py`)
```python
class ExploitAgent(BaseAgent):
    """Exploitation (user-approved only)"""

    async def _execute() -> AgentResult:
        # For each finding with user decision:
        #   if decision == SKIP:
        #       continue
        #   elif decision == SIMPLE_POC:
        #       1. Generate PoC (LLM)
        #       2. Execute PoC (android-mcp, frida)
        #       3. Capture evidence
        #       4. Update finding
        #   elif decision == OFFLINE_GUIDE:
        #       1. Generate manual guide (LLM)
        #       2. Attach to finding
        # 7. Create handoff to Report Agent

    # Returns: List[Finding] (with PoCs/guides)
```

**4. Report Agent** (`backend/app/agents/report.py`)
```python
class ReportAgent(BaseAgent):
    """Report generation"""

    async def _execute() -> AgentResult:
        # 1. Aggregate findings
        # 2. Calculate statistics
        # 3. Enrich findings
        # 4. Generate executive summary (LLM)
        # 5. Generate remediation plan (LLM)
        # 6. For each format (markdown, html, pdf, json):
        #      Generate report
        # 7. Return report paths

    # Returns: Dict[format: str, path: str]
```

---

### Layer 5: MCP Tool Layer

```
┌─────────────────────────────────────────────────────┐
│                  TOOL ROUTER                        │
│  ├── Capability-based selection                    │
│  ├── Load balancing                                │
│  └── Error recovery                                │
└────────┬────────────────────────────────────────────┘
         │
    ┌────┴────┬────────┬────────┬────────┐
    ▼         ▼        ▼        ▼        ▼
┌────────┐┌────────┐┌────────┐┌────────┐┌────────┐
│apktool ││ mobsf  ││ frida  ││ jadx   ││ ghidra │
│  mcp   ││  mcp   ││ wrap   ││ wrap   ││  mcp   │
└────────┘└────────┘└────────┘└────────┘└────────┘
```

**Status**: ✅ MCP adapters implemented, ⚠️ Tool Router needs completion

**MCP Adapters** (`backend/app/mcp/adapters/`):
- `mobsf.py` - MobSF static analysis adapter
- `android.py` - Android device adapter (ADB, intents, etc.)

**CLI Tool Wrappers** (`backend/app/mcp/wrappers/`):
- `frida_wrapper.py` - Frida CLI wrapper
- `jadx_wrapper.py` - JADX decompiler wrapper
- `semgrep_wrapper.py` - Semgrep SAST wrapper
- `nuclei_wrapper.py` - Nuclei vulnerability scanner wrapper

**Tool Router** (`backend/app/mcp/registry.py`):
```python
class ToolRouter:
    async def call(tool: str, method: str, params: Dict) -> Dict:
        # Route call to appropriate MCP server or wrapper

    async def call_with_fallback(capability: str, method: str, params: Dict) -> Dict:
        # Try multiple tools with same capability
```

---

### Layer 6: Shared Services

```
┌────────────┬──────────────┬──────────────┬─────────────┐
│ LLM Engine │ Memory Mgr   │ Context Mgr  │ RAG (opt)   │
│ (Ollama)   │              │              │ (Qdrant)    │
└────────────┴──────────────┴──────────────┴─────────────┘
```

**Status**:
- ✅ LLM Engine: Implemented (`backend/app/llm/client.py`)
- ⚠️ Memory Manager: Needs implementation
- ⚠️ Context Manager: Needs implementation
- 🔜 RAG: Phase 9 (next phase)

#### LLM Client (`backend/app/llm/client.py`)
```python
class LLMClient:
    async def generate(prompt, response_format="text|json") -> str | Dict
        # Generate completion
        # Support JSON extraction from markdown blocks

    async def generate_stream(prompt) -> AsyncGenerator
        # Streaming generation

    async def chat(messages, response_format) -> str | Dict
        # Chat completion with history
```

**Usage in Agents**:
```python
# Load prompt template
prompt = load_prompt("agents/recon/prioritize_targets.txt", {
    "attack_surface": attack_surface_json,
    "build_type": "production"
})

# Generate structured response
targets = await self.llm.generate(prompt, response_format="json")
```

---

### Layer 7: Data Layer

```
┌────────────┬────────────┬─────────────────┬─────────────┐
│ PostgreSQL │   Redis    │ File Storage    │   Qdrant    │
│ (Primary)  │  (Cache)   │ (APKs/Reports)  │  (RAG)      │
└────────────┴────────────┴─────────────────┴─────────────┘
```

**Status**: ✅ All running in Docker

**Database Models** (`backend/app/models/models.py`):
- User, Scan, APK, Device
- Finding, Evidence
- ExploitDecision (for Decision Gate)
- Report

**Docker Services**:
- PostgreSQL: `droidguard-postgres:5432`
- Redis: `droidguard-redis:6379`
- MobSF: `droidguard-mobsf:8001`
- Qdrant: `droidguard-qdrant:6333` (for Phase 9)

---

## Key Data Structures

### Handoff Structure
```python
@dataclass
class Handoff:
    from_agent: AgentType      # Source agent
    to_agent: AgentType        # Target agent
    scan_id: UUID              # Scan context
    context: Dict[str, Any]    # Agent-specific data
    findings: List[Finding]    # Discovered findings
    suggestions: List[str]     # Recommendations
    confidence: float          # 0.0-1.0
    reasoning: str             # LLM explanation
```

### Finding Structure
```python
class Finding:
    id: UUID
    scan_id: UUID
    category: str              # STORAGE, NETWORK, CRYPTO, etc.
    title: str
    description: str
    severity: str              # critical, high, medium, low, info
    cvss_score: float
    owasp_category: str        # M1, M2, etc.
    affected_component: str
    evidence: Dict             # Screenshots, logs, code snippets
    exploit_tier: int          # 1=safe, 2=basic, 3=moderate, 4=aggressive
    exploit_decision: str      # SKIP, SIMPLE_POC, OFFLINE_GUIDE (from user)
    exploit_result: Dict       # PoC output or guide content
```

### Decision Gate Structure
```python
class ExploitDecision:
    id: UUID
    scan_id: UUID
    finding_id: UUID
    decision_type: str         # SKIP | SIMPLE_POC | OFFLINE_GUIDE
    decided_at: datetime
    timeout_applied: bool      # True if auto-skipped on timeout
```

---

## Critical Patterns

### 1. Agent Execution Pattern
```python
# In MissionControl._execute_agent()
agent_class = {
    ScanState.RECON: ReconAgent,
    ScanState.ATTACK: AttackAgent,
    ScanState.EXPLOIT: ExploitAgent,
    ScanState.REPORT: ReportAgent
}[state]

agent = agent_class(
    scan_id=scan_id,
    config=agent_config,
    llm_client=llm_client,
    memory_manager=memory_manager,
    tool_router=tool_router,
    event_emitter=event_emitter
)

await agent.initialize(context)
result = await agent.execute()

# Handle handoff
if result.handoff:
    next_state = self._get_state_for_agent(result.handoff.to_agent)
    await self._transition_to_state(scan_id, next_state)
```

### 2. Tool Invocation Pattern
```python
# In any agent
result = await self.tools.call(
    tool="apktool-mcp",
    method="decode_apk",
    params={
        "apk_path": self.apk_path,
        "output_dir": "/tmp/output"
    }
)
```

### 3. LLM Prompt Pattern
```python
# Load template
prompt = load_prompt("agents/recon/analyze_manifest.txt", {
    "manifest_xml": manifest_content,
    "build_type": "production"
})

# Generate structured response
analysis = await self.llm.generate(prompt, response_format="json")

# Result is parsed JSON:
# {
#   "exported_components": [...],
#   "dangerous_permissions": [...],
#   "attack_vectors": [...]
# }
```

### 4. Event Emission Pattern
```python
# Emit progress events
await self.events.emit("agent_progress", {
    "scan_id": str(self.scan_id),
    "agent_type": self.agent_type.value,
    "progress": 0.45,
    "message": "Analyzing manifest..."
})

# Emit findings
await self.events.emit("finding.discovered", {
    "scan_id": str(self.scan_id),
    "finding_id": str(finding.id),
    "severity": finding.severity,
    "title": finding.title
})
```

### 5. Decision Gate Pattern
```python
# In MissionControl._handle_decision_gate()

# 1. Collect all findings needing decisions
findings_needing_decision = [f for f in findings if f.exploit_tier >= 3]

# 2. Emit event
await self.events.emit("decision_gate_entered", {
    "scan_id": str(scan_id),
    "finding_count": len(findings_needing_decision),
    "findings": [f.to_dict() for f in findings_needing_decision]
})

# 3. Create future and wait (with timeout)
future = asyncio.Future()
self.decision_futures[scan_id] = future

try:
    decisions = await asyncio.wait_for(future, timeout=self.decision_gate_timeout)
except asyncio.TimeoutError:
    # Auto-skip all findings
    decisions = {f.id: "SKIP" for f in findings_needing_decision}

# 4. Apply decisions to database
for finding_id, decision in decisions.items():
    # Save ExploitDecision

# 5. Continue to EXPLOIT
await self._transition_to_state(scan_id, ScanState.EXPLOIT)
```

---

## Integration Points with android-pentest Skill

The android-pentest skill at `/Users/pradeepsuvarna/.claude/skills/android-pentest/` provides:

### Pre-built Frida Scripts
Located in skill's `/scripts/` directory:
- `ssl_pinning_bypass.js` - Used by Exploit Agent (NETWORK category)
- `root_bypass.js` - Used by Attack Agent (initial setup)
- `crypto_hooks.js` - Used by Exploit Agent (CRYPTO category)
- `keystore_hooks.js` - Used by Exploit Agent (AUTH category)

### Integration in Code
```python
# In backend/app/mcp/wrappers/frida_wrapper.py
FRIDA_SCRIPTS_DIR = "/Users/pradeepsuvarna/.claude/skills/android-pentest/scripts"

class FridaWrapper:
    async def bypass_ssl_pinning(package_name: str) -> Dict:
        script_path = f"{FRIDA_SCRIPTS_DIR}/ssl_pinning_bypass.js"
        # Execute script via frida CLI

    async def hook_crypto_operations(package_name: str) -> Dict:
        script_path = f"{FRIDA_SCRIPTS_DIR}/crypto_hooks.js"
        # Execute script via frida CLI
```

---

## Verified File Paths

### Key Backend Files
```
backend/app/
├── main.py                          # FastAPI app entry point
├── orchestrator/
│   ├── mission_control.py           # Main orchestrator
│   └── workflow.py                  # State machine
├── agents/
│   ├── base.py                      # Base agent class
│   ├── recon.py                     # Recon agent
│   ├── attack.py                    # Attack agent
│   ├── exploit.py                   # Exploit agent
│   └── report.py                    # Report agent
├── llm/
│   └── client.py                    # LLM client
├── mcp/
│   ├── registry.py                  # Tool router
│   ├── adapters/
│   │   ├── mobsf.py
│   │   └── android.py
│   └── wrappers/
│       ├── frida_wrapper.py
│       ├── jadx_wrapper.py
│       ├── semgrep_wrapper.py
│       └── nuclei_wrapper.py
├── models/
│   └── models.py                    # Database models
├── api/
│   ├── auth.py
│   ├── scans.py
│   ├── decisions.py
│   └── websocket.py
└── core/
    ├── config.py
    ├── database.py
    └── events.py
```

### Prompt Templates
```
prompts/
├── agents/
│   ├── recon/
│   │   ├── analyze_manifest.txt
│   │   ├── technology_fingerprint.txt
│   │   ├── discover_apis.txt
│   │   └── prioritize_targets.txt
│   ├── attack/
│   │   ├── generate_dynamic_tests.txt
│   │   └── assess_exploitability.txt
│   └── report/
│       ├── generate_executive_summary.txt
│       ├── generate_finding_writeup.txt
│       └── generate_remediation_plan.txt
└── exploit/
    ├── generate_poc.txt
    └── generate_offline_guide.txt
```

---

## Current Implementation Status

### ✅ Completed (Phases 1-7)

1. **Backend Foundation**
   - FastAPI app structure
   - PostgreSQL + SQLAlchemy models
   - JWT authentication
   - WebSocket events

2. **Orchestration**
   - MissionControl class
   - State machine (ScanWorkflow)
   - Agent lifecycle management
   - Decision gate logic (blocking)

3. **Agents**
   - BaseAgent abstract class
   - ReconAgent (attack surface mapping)
   - AttackAgent (vulnerability detection)
   - ExploitAgent (user-approved exploitation)
   - ReportAgent (multi-format reporting)

4. **MCP Layer**
   - MobSF adapter
   - Android device adapter
   - CLI tool wrappers (Frida, JADX, Semgrep, Nuclei)
   - Tool registry

5. **LLM Integration**
   - Ollama client (generate, chat, streaming)
   - JSON extraction from responses
   - Prompt template system

6. **Frontend**
   - Next.js 14 web UI
   - WebSocket real-time updates
   - Decision gate UI component

7. **CLI**
   - Python Click-based CLI
   - Rich formatting
   - WebSocket progress tracking

8. **Integration Tests**
   - 96 integration tests written
   - 16 passing (16.7%)
   - Test infrastructure validated

### ⚠️ In Progress (Phase 8)

- Integration test failures (expected for TDD)
- Some API endpoints incomplete
- Memory manager not implemented
- Context manager not implemented

### 🔜 Next (Phase 9)

- RAG system (Qdrant integration)
- Knowledge base population
- Learning from past scans

---

## Critical Architecture Constraints

### 1. Decision Gate is BLOCKING
```python
# This is a HARD REQUIREMENT
# MissionControl MUST block at DECISION_GATE
# Exploit Agent ONLY runs AFTER user decisions
```

### 2. Agent Autonomy Levels
```yaml
Level 0 (Manual): User approves every test
Level 1 (Semi-Auto): Auto detect, block before exploit
Level 2 (Full-Auto): Auto detect + exploit tier 1-2 only
Level 3 (Advanced): Auto everything (for dev builds only)
```

### 3. Exploit Tiers
```yaml
Tier 1 (Safe): Read-only operations, no state change
Tier 2 (Basic): Basic data extraction, reversible
Tier 3 (Moderate): State changes, requires user approval
Tier 4 (Aggressive): Destructive tests, requires user approval
```

**Rule**: Tiers 3-4 ALWAYS require user decision, regardless of autonomy level.

### 4. Tool Capabilities
```yaml
# Tools are capability-based, not tool-specific
# Example: "decode_apk" capability can be satisfied by:
#   - apktool-mcp
#   - mobile-mcp
# Tool Router selects best available tool
```

### 5. Handoff Structure
```python
# Handoffs MUST be structured, JSON-serializable
# Next agent MUST be able to resume from handoff alone
# No reliance on shared memory (agents are isolated)
```

---

## Verification Complete ✅

I have verified and understand:

1. ✅ **4-Agent Pipeline**: Recon → Attack → Exploit → Report
2. ✅ **MissionControl Orchestrator**: State machine, agent lifecycle
3. ✅ **Decision Gate Blocking**: Pre-exploitation user approval
4. ✅ **MCP Tool Layer**: Adapters and wrappers for external tools
5. ✅ **LLM Integration**: Ollama for reasoning and content generation
6. ✅ **Agent Structure**: BaseAgent, handoffs, tool access
7. ✅ **WebSocket Events**: Real-time progress to clients
8. ✅ **Database Models**: Scans, Findings, Decisions, Reports
9. ✅ **android-pentest Skill**: Frida scripts integration
10. ✅ **Frontend/CLI**: User interfaces for scan management

---

## Ready to Proceed

Architecture understanding re-established. System design is sound and implementation is on track.

**Current Phase**: Phase 8 - Integration Testing (in progress)
**Next Phase**: Phase 9 - RAG Integration
**Recommendation**: Complete critical test fixes, then proceed to Phase 9

All architectural constraints and patterns confirmed. No realignment needed - architecture is correct as implemented.

---

*Document Generated*: 2026-01-25
*Purpose*: Context re-establishment and architectural verification
*Status*: ✅ **VERIFIED**
