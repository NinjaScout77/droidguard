# DroidGuard AI v2.0 - Architecture Specification

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-23
Status: APPROVED
Dependencies: None (root document)
```

---

## 1. SYSTEM OVERVIEW

### 1.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT LAYER                                        │
│  ┌───────────────────┐  ┌───────────────────┐  ┌───────────────────────────┐   │
│  │     Web UI        │  │       CLI         │  │      REST API             │   │
│  │  (React + TS)     │  │   (Python/Click)  │  │   (External Integration)  │   │
│  └─────────┬─────────┘  └─────────┬─────────┘  └─────────────┬─────────────┘   │
└────────────┼──────────────────────┼──────────────────────────┼─────────────────┘
             │                      │                          │
             └──────────────────────┼──────────────────────────┘
                                    │ HTTP/WebSocket
┌───────────────────────────────────▼─────────────────────────────────────────────┐
│                              API GATEWAY                                         │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  FastAPI Application                                                     │   │
│  │  - Authentication (JWT)                                                  │   │
│  │  - Rate Limiting                                                         │   │
│  │  - Audit Logging                                                         │   │
│  │  - Request Validation                                                    │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  Routes:                                                                         │
│  /api/v1/auth     - Authentication                                              │
│  /api/v1/scans    - Scan management                                             │
│  /api/v1/findings - Vulnerability findings                                      │
│  /api/v1/reports  - Report generation                                           │
│  /api/v1/devices  - Device management                                           │
│  /api/v1/agents   - Agent control                                               │
│  /ws/scan/{id}    - Real-time scan progress                                     │
│  /ws/device/{id}  - Device screen streaming                                     │
└───────────────────────────────────┬─────────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────────────┐
│                           ORCHESTRATION LAYER                                    │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │                      MISSION CONTROL                                     │   │
│  │  - Receives scan requests                                                │   │
│  │  - Manages agent lifecycle                                               │   │
│  │  - Coordinates handoffs                                                  │   │
│  │  - Enforces user decisions                                               │   │
│  │  - Maintains scan state                                                  │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                             │
│         ┌──────────────────────────┼──────────────────────────┐                 │
│         ▼                          ▼                          ▼                 │
│  ┌─────────────┐           ┌─────────────┐           ┌─────────────┐           │
│  │   RECON     │──────────▶│   ATTACK    │──────────▶│   EXPLOIT   │           │
│  │   AGENT     │           │   AGENT     │           │   AGENT     │           │
│  └─────────────┘           └─────────────┘           └─────────────┘           │
│         │                          │                          │                 │
│         └──────────────────────────┼──────────────────────────┘                 │
│                                    ▼                                             │
│                            ┌─────────────┐                                      │
│                            │   REPORT    │                                      │
│                            │   AGENT     │                                      │
│                            └─────────────┘                                      │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │                      SHARED SERVICES                                     │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │   │
│  │  │ LLM Engine  │  │  Memory     │  │  Context    │  │    RAG      │    │   │
│  │  │ (Ollama)    │  │  Manager    │  │  Manager    │  │  (Optional) │    │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
└───────────────────────────────────┬─────────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────────────┐
│                              MCP LAYER                                           │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │                         TOOL ROUTER                                      │   │
│  │  - Capability-based tool selection                                       │   │
│  │  - Load balancing                                                        │   │
│  │  - Error recovery                                                        │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐      │
│  │android- │ │ mobsf-  │ │ frida-  │ │ jadx-   │ │ burp-   │ │ ghidra- │      │
│  │  mcp    │ │  mcp    │ │  mcp    │ │  mcp    │ │  mcp    │ │  mcp    │      │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘      │
│                                                                                  │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐                   │
│  │apktool- │ │semgrep- │ │nuclei-  │ │ mobile- │ │  ...    │                   │
│  │  mcp    │ │  mcp    │ │  mcp    │ │  mcp    │ │         │                   │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘                   │
└───────────────────────────────────┬─────────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────────────┐
│                            DEVICE LAYER                                          │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  ADB Bridge    │    Frida Server    │    scrcpy Stream                  │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                             │
│                          ┌─────────▼─────────┐                                  │
│                          │  Android Device   │                                  │
│                          │  (Physical/AVD)   │                                  │
│                          └───────────────────┘                                  │
└─────────────────────────────────────────────────────────────────────────────────┘

                              DATA LAYER
┌─────────────────────────────────────────────────────────────────────────────────┐
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────────────┐ │
│  │   PostgreSQL    │  │     Redis       │  │      File Storage               │ │
│  │   (Primary DB)  │  │   (Cache/Queue) │  │  (APKs, Reports, Evidence)      │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────────────────────┘ │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │                    Qdrant (Vector DB - RAG)                              │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. AGENT ARCHITECTURE

### 2.1 Agent Base Structure

Every agent follows this structure:

```python
class BaseAgent:
    """Base class for all agents."""
    
    # Identity
    agent_id: str           # Unique identifier
    agent_type: AgentType   # RECON | ATTACK | EXPLOIT | REPORT
    
    # State
    status: AgentStatus     # IDLE | RUNNING | WAITING | COMPLETED | FAILED
    current_task: Task      # Current task being executed
    
    # Dependencies
    llm: LLMClient          # LLM interface
    memory: MemoryManager   # Context management
    tools: ToolRouter       # MCP tool access
    
    # Methods (all async)
    async def initialize(self, context: ScanContext) -> None
    async def execute(self) -> AgentResult
    async def handle_handoff(self, handoff: Handoff) -> None
    async def pause(self) -> None
    async def resume(self) -> None
    async def terminate(self) -> None
```

### 2.2 Agent Communication

```
HANDOFF STRUCTURE:
┌─────────────────────────────────────────────────────────────────┐
│  Handoff                                                        │
│  ├── id: UUID                                                   │
│  ├── from_agent: AgentType                                      │
│  ├── to_agent: AgentType                                        │
│  ├── priority: HIGH | MEDIUM | LOW                              │
│  ├── context:                                                   │
│  │   ├── scan_id: UUID                                          │
│  │   ├── target: TargetInfo                                     │
│  │   ├── findings: List[Finding]                                │
│  │   ├── evidence: Dict                                         │
│  │   └── suggestions: List[str]                                 │
│  └── metadata:                                                  │
│      ├── created_at: datetime                                   │
│      ├── confidence: float                                      │
│      └── reasoning: str                                         │
└─────────────────────────────────────────────────────────────────┘
```

### 2.3 Agent Flow

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              SCAN WORKFLOW                                       │
│                                                                                  │
│  USER INPUT                                                                      │
│  ├── APK File                                                                   │
│  ├── Build Type (dev/staging/prod)                                              │
│  ├── Categories to Test                                                         │
│  ├── Autonomy Level                                                             │
│  └── Exploitation Preferences                                                   │
│                                                                                  │
│  ════════════════════════════════════════════════════════════════════════════  │
│                                                                                  │
│  PHASE 1: RECONNAISSANCE                                                        │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  RECON AGENT                                                             │   │
│  │  Input: APK file                                                         │   │
│  │  Process:                                                                │   │
│  │    1. Extract APK (apktool)                                              │   │
│  │    2. Analyze manifest                                                   │   │
│  │    3. Decompile code (jadx)                                              │   │
│  │    4. Static analysis (MobSF)                                            │   │
│  │    5. Technology fingerprinting                                          │   │
│  │    6. Map attack surface                                                 │   │
│  │    7. Identify API endpoints                                             │   │
│  │    8. Analyze native binaries (if enabled)                               │   │
│  │  Output: AttackSurfaceDocument                                           │   │
│  │  Handoff To: ATTACK AGENT                                                │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  ════════════════════════════════════════════════════════════════════════════  │
│                                                                                  │
│  PHASE 2: DETECTION                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  ATTACK AGENT                                                            │   │
│  │  Input: AttackSurfaceDocument                                            │   │
│  │  Process:                                                                │   │
│  │    1. Generate test cases (pre-defined + dynamic)                        │   │
│  │    2. Prioritize by attack surface                                       │   │
│  │    3. Execute tests per category                                         │   │
│  │    4. Validate findings with LLM                                         │   │
│  │    5. Assess exploitability                                              │   │
│  │    6. Correlate findings                                                 │   │
│  │  Output: List[Finding] with exploitability assessment                    │   │
│  │  Handoff To: USER DECISION GATE                                          │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  ════════════════════════════════════════════════════════════════════════════  │
│                                                                                  │
│  USER DECISION GATE (MANDATORY)                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  Display: All findings with:                                             │   │
│  │    - Severity                                                            │   │
│  │    - Exploitability (Yes/No/Maybe)                                       │   │
│  │    - Confidence score                                                    │   │
│  │                                                                          │   │
│  │  User Options per Finding:                                               │   │
│  │    [ ] Skip - Report as-is                                               │   │
│  │    [ ] Simple PoC - Safe automated exploitation                          │   │
│  │    [ ] Offline Guide - Generate manual exploitation guide                │   │
│  │                                                                          │   │
│  │  Bulk Options:                                                           │   │
│  │    [Apply to All Critical] [Apply to All High] [Select All] [Continue]  │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  ════════════════════════════════════════════════════════════════════════════  │
│                                                                                  │
│  PHASE 3: EXPLOITATION (Based on User Selection)                                │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  EXPLOIT AGENT                                                           │   │
│  │  Input: User-approved findings                                           │   │
│  │  Process:                                                                │   │
│  │    For each "Simple PoC" finding:                                        │   │
│  │      1. Generate safe PoC code                                           │   │
│  │      2. Execute on device                                                │   │
│  │      3. Capture evidence                                                 │   │
│  │      4. Update finding status                                            │   │
│  │    For each "Offline Guide" finding:                                     │   │
│  │      1. Generate detailed exploitation guide                             │   │
│  │      2. Include step-by-step commands                                    │   │
│  │      3. Add safety warnings                                              │   │
│  │  Output: ExploitedFindings + OfflineGuides                               │   │
│  │  Handoff To: REPORT AGENT                                                │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
│  ════════════════════════════════════════════════════════════════════════════  │
│                                                                                  │
│  PHASE 4: REPORTING                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  REPORT AGENT                                                            │   │
│  │  Input: All findings + evidence                                          │   │
│  │  Process:                                                                │   │
│  │    1. Aggregate findings                                                 │   │
│  │    2. Calculate severity/CVSS                                            │   │
│  │    3. Write detection walkthroughs                                       │   │
│  │    4. Write exploitation walkthroughs                                    │   │
│  │    5. Generate remediation advice                                        │   │
│  │    6. Format for target platform                                         │   │
│  │  Output: Report in selected format(s)                                    │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. AUTONOMY LEVELS

### 3.1 Level Definitions

| Level | Name | Behavior |
|-------|------|----------|
| **0** | Manual | Agent suggests, user executes everything |
| **1** | Guided | Agent executes with approval at each step |
| **2** | Semi-Auto | Agent executes tests, stops at exploitation gate |
| **3** | Full-Auto | Agent executes everything, reports at end |

### 3.2 Decision Points by Level

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         AUTONOMY DECISION MATRIX                                 │
│                                                                                  │
│  Decision Point              │ L0-Manual │ L1-Guided │ L2-Semi │ L3-Full       │
│  ────────────────────────────┼───────────┼───────────┼─────────┼───────────────│
│  Start recon                 │  Approve  │   Auto    │  Auto   │    Auto       │
│  Run static analysis         │  Approve  │   Auto    │  Auto   │    Auto       │
│  Start dynamic testing       │  Approve  │  Approve  │  Auto   │    Auto       │
│  Execute each test           │  Approve  │   Auto    │  Auto   │    Auto       │
│  EXPLOITATION GATE           │  APPROVE  │  APPROVE  │ APPROVE │   APPROVE     │
│  Run simple PoC              │  Approve  │  Approve  │  Auto   │    Auto       │
│  Generate report             │  Approve  │   Auto    │  Auto   │    Auto       │
│                                                                                  │
│  Note: EXPLOITATION GATE always requires approval regardless of level           │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. MEMORY ARCHITECTURE

### 4.1 Three-Tier Memory System

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           MEMORY HIERARCHY                                       │
│                                                                                  │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  L1: WORKING MEMORY (In-Prompt)                                          │   │
│  │  ────────────────────────────────                                        │   │
│  │  Size: ~4,000 tokens                                                     │   │
│  │  Contents:                                                               │   │
│  │    - Current task definition                                             │   │
│  │    - Immediate context (last 2-3 tool outputs)                           │   │
│  │    - Active finding being processed                                      │   │
│  │    - Current agent state                                                 │   │
│  │  Lifetime: Single LLM call                                               │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                             │
│                                    ▼                                             │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  L2: SESSION MEMORY (Vector DB - Scan Scope)                             │   │
│  │  ─────────────────────────────────────────                               │   │
│  │  Storage: Redis + pgvector                                               │   │
│  │  Contents:                                                               │   │
│  │    - All findings from current scan                                      │   │
│  │    - Attack surface document (compressed)                                │   │
│  │    - Tool outputs (indexed, searchable)                                  │   │
│  │    - Failed attempts (to avoid repetition)                               │   │
│  │    - Agent decisions and reasoning                                       │   │
│  │  Retrieval: Top-K by embedding similarity                                │   │
│  │  Lifetime: Single scan session                                           │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                             │
│                                    ▼                                             │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │  L3: PERSISTENT MEMORY (RAG Knowledge Base)                              │   │
│  │  ──────────────────────────────────────────                              │   │
│  │  Storage: Qdrant (Vector Database)                                       │   │
│  │  Embeddings: Sentence Transformers (all-mpnet-base-v2)                   │   │
│  │  Contents:                                                               │   │
│  │    - HackerOne reports (android-specific)                                │   │
│  │    - OWASP MASTG/MASVS knowledge                                         │   │
│  │    - User's past successful findings                                     │   │
│  │    - Per-target history (previous scans of same app)                     │   │
│  │    - Expert rules and heuristics                                         │   │
│  │    - Frida script library                                                │   │
│  │  Retrieval: Query-based semantic search                                  │   │
│  │  Lifetime: Permanent (with updates)                                      │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 4.2 RAG Configuration

#### Embedding Model Selection

For Android security testing with HackerOne reports, we use **Sentence Transformers** with `all-mpnet-base-v2`:

| Factor | Ollama `nomic-embed-text` | Sentence Transformers `all-mpnet-base-v2` |
|--------|---------------------------|-------------------------------------------|
| **Quality** | Good | **Better** |
| **Technical Content** | Decent | **Excellent** |
| **Security Terms** | Good | **Best** |
| **Dimensions** | 768 | 768 |
| **Recommendation** | General use | **Security RAG ✅** |

#### Why `all-mpnet-base-v2` for Security Content?

1. **Better semantic understanding** of technical terms:
   - Vulnerability types: "SQL injection", "XSS", "IDOR", "authentication bypass"
   - Android-specific: "exported activity", "content provider", "intent spoofing"

2. **Trained on diverse sources** including Stack Overflow, technical documentation

3. **Industry standard** for RAG in security tools

#### RAG Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                    DroidGuard AI RAG Pipeline                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────┐    ┌─────────────────────────────────────────┐│
│  │ HackerOne       │    │ Sentence Transformers                   ││
│  │ Reports (JSON)  │───▶│ all-mpnet-base-v2                       ││
│  └─────────────────┘    │ (768-dim embeddings)                    ││
│                         └────────────────┬────────────────────────┘│
│  ┌─────────────────┐                     │                         │
│  │ OWASP MASTG/    │───▶                 ▼                         │
│  │ MASVS Docs      │    ┌─────────────────────────────────────────┐│
│  └─────────────────┘    │ Qdrant Vector Database                  ││
│                         │ Collections:                            ││
│  ┌─────────────────┐    │   - hackerone_reports                   ││
│  │ Frida Scripts   │───▶│   - owasp_knowledge                     ││
│  │ Library         │    │   - frida_scripts                       ││
│  └─────────────────┘    │   - past_findings                       ││
│                         └────────────────┬────────────────────────┘│
│                                          │                         │
│                                          ▼                         │
│                         ┌─────────────────────────────────────────┐│
│                         │ Semantic Search & Retrieval             ││
│                         │ - Similar vulnerabilities               ││
│                         │ - Exploitation techniques               ││
│                         │ - Remediation guidance                  ││
│                         │ - Relevant Frida scripts                ││
│                         └─────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────┘
```

#### RAG Configuration

```python
# config/rag_config.py
RAG_CONFIG = {
    "enabled": True,
    "embedding": {
        "provider": "sentence-transformers",  # or "ollama"
        "model": "all-mpnet-base-v2",         # Best for security content
        "dimensions": 768,
        "batch_size": 32,
    },
    "vector_db": {
        "provider": "qdrant",
        "url": "http://localhost:6333",
        "collections": {
            "hackerone": "hackerone_reports",
            "owasp": "owasp_knowledge",
            "frida": "frida_scripts",
            "findings": "past_findings",
        }
    },
    "retrieval": {
        "top_k": 5,
        "score_threshold": 0.7,
        "rerank": True,
    },
    "sources": {
        "hackerone_dir": "./data/hackerone_reports",
        "owasp_dir": "./data/owasp",
        "frida_dir": "./data/frida_scripts",
    }
}
```

### 4.3 Context Building Algorithm

```python
def build_context(task: Task, scan: Scan) -> str:
    """Build LLM context with token budget management."""
    
    TOKEN_BUDGET = 6000  # Leave 2000 for response
    context_parts = []
    
    # Priority 1: Current task (ALWAYS included)
    task_context = format_task(task)  # ~500 tokens
    context_parts.append(("task", task_context, 500))
    
    # Priority 2: Scan summary (ALWAYS included)
    summary = compress_scan_state(scan)  # ~300 tokens
    context_parts.append(("summary", summary, 300))
    
    # Priority 3: Relevant L2 memory (top-3)
    relevant_findings = vector_search(
        query=task.description,
        collection="session_memory",
        top_k=3
    )  # ~600 tokens
    context_parts.append(("findings", format_findings(relevant_findings), 600))
    
    # Priority 4: RAG knowledge (top-2)
    if RAG_ENABLED:
        rag_context = rag_query(task.description, top_k=2)  # ~400 tokens
        context_parts.append(("rag", format_rag(rag_context), 400))
    
    # Priority 5: Recent tool outputs (last 2)
    tool_outputs = get_recent_outputs(limit=2)  # ~500 tokens
    context_parts.append(("tools", format_outputs(tool_outputs), 500))
    
    # Assemble within budget
    return assemble_within_budget(context_parts, TOKEN_BUDGET)
```

---

## 5. EXPLOITATION TIERS

### 5.1 Tier Definitions

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           EXPLOITATION TIERS                                     │
│                                                                                  │
│  TIER 0: DETECTION ONLY (Always Automated)                                      │
│  ─────────────────────────────────────────                                      │
│  Risk Level: None                                                               │
│  Automation: Full                                                               │
│  Examples:                                                                       │
│    - "SQL injection pattern found in code"                                      │
│    - "Exported activity with no permission"                                     │
│    - "Hardcoded API key detected"                                               │
│  Output: Finding with exploitability assessment                                 │
│                                                                                  │
│  ════════════════════════════════════════════════════════════════════════════  │
│                                                                                  │
│  TIER 1: SAFE VALIDATION (Automated with Approval)                              │
│  ─────────────────────────────────────────────────                              │
│  Risk Level: Minimal                                                            │
│  Automation: After user approval                                                │
│  Examples:                                                                       │
│    - Send `' OR '1'='1` to test field                                           │
│    - Call exported activity with benign intent                                  │
│    - Request API endpoint without auth                                          │
│  Output: Confirmation of vulnerability existence                                │
│                                                                                  │
│  ════════════════════════════════════════════════════════════════════════════  │
│                                                                                  │
│  TIER 2: SIMPLE POC (Automated with Approval)                                   │
│  ────────────────────────────────────────────                                   │
│  Risk Level: Low                                                                │
│  Automation: After user approval                                                │
│  Examples:                                                                       │
│    - Extract 1 row from vulnerable table (not full dump)                        │
│    - Take screenshot of bypassed screen                                         │
│    - Read single SharedPreference value                                         │
│  Output: Minimal evidence proving impact                                        │
│                                                                                  │
│  ════════════════════════════════════════════════════════════════════════════  │
│                                                                                  │
│  TIER 3: GUIDED EXPLOITATION (Manual - User Executes)                           │
│  ────────────────────────────────────────────────────                           │
│  Risk Level: Medium                                                             │
│  Automation: None - Guide only                                                  │
│  Examples:                                                                       │
│    - Full database extraction                                                   │
│    - Session hijacking                                                          │
│    - Privilege escalation                                                       │
│  Output: Step-by-step guide with commands                                       │
│                                                                                  │
│  ════════════════════════════════════════════════════════════════════════════  │
│                                                                                  │
│  TIER 4: ADVANCED CHAINS (Manual - User Executes)                               │
│  ────────────────────────────────────────────────                               │
│  Risk Level: High                                                               │
│  Automation: None - Documentation only                                          │
│  Examples:                                                                       │
│    - Multi-step attack chains                                                   │
│    - RCE exploitation                                                           │
│    - Data exfiltration                                                          │
│  Output: Comprehensive attack documentation                                     │
│                                                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 5.2 Tier Assignment Logic

```python
TIER_ASSIGNMENT = {
    "SQLI": {
        "detection": 0,
        "validation": 1,  # ' OR '1'='1
        "simple_poc": 2,  # Extract 1 row
        "full_exploit": 3  # Full dump - MANUAL
    },
    "EXPORTED_ACTIVITY": {
        "detection": 0,
        "validation": 1,  # Launch with benign intent
        "simple_poc": 2,  # Screenshot of protected screen
        "full_exploit": 3  # Data extraction - MANUAL
    },
    "HARDCODED_KEY": {
        "detection": 0,
        "validation": 1,  # Verify key format
        "simple_poc": 2,  # Use key for one API call
        "full_exploit": 3  # Full API abuse - MANUAL
    },
    # ... etc
}
```

---

## 6. BUILD TYPE HANDLING

### 6.1 Build Type Configurations

```python
BUILD_CONFIGS = {
    "development": {
        "skip_tests": [
            "SSL_PINNING_BYPASS",
            "ROOT_DETECTION_BYPASS", 
            "EMULATOR_DETECTION_BYPASS",
            "DEBUG_DETECTION_BYPASS",
            "INTEGRITY_CHECK_BYPASS"
        ],
        "prioritize_tests": [
            "HARDCODED_SECRETS",
            "INSECURE_STORAGE",
            "EXPOSED_COMPONENTS",
            "CLEARTEXT_TRAFFIC",
            "DEBUG_LOGGING"
        ],
        "assume_features": {
            "ssl_pinning": False,
            "root_detection": False,
            "debug_protection": False
        }
    },
    "staging": {
        "skip_tests": [],
        "prioritize_tests": [
            "API_SECURITY",
            "AUTH_BYPASS",
            "BUSINESS_LOGIC"
        ],
        "assume_features": {
            "ssl_pinning": "detect",  # Auto-detect
            "root_detection": "detect",
            "debug_protection": "detect"
        }
    },
    "production": {
        "skip_tests": [],
        "prioritize_tests": [
            "SSL_PINNING_BYPASS",
            "ROOT_DETECTION_BYPASS",
            "ANTI_TAMPERING"
        ],
        "assume_features": {
            "ssl_pinning": True,
            "root_detection": True,
            "debug_protection": True
        }
    },
    "custom": {
        # User defines all settings
    }
}
```

---

## 7. RATE LIMITING & AUDIT

### 7.1 Rate Limiting

```python
RATE_LIMITS = {
    "device_commands": {
        "max_per_minute": 60,
        "max_per_hour": 1000,
        "cooldown_on_error": 5  # seconds
    },
    "api_requests": {
        "max_per_minute": 100,
        "max_per_hour": 3000
    },
    "llm_calls": {
        "max_per_minute": 20,
        "max_per_hour": 500
    },
    "exploitation_attempts": {
        "max_per_finding": 3,
        "cooldown_between": 10  # seconds
    }
}
```

### 7.2 Audit Trail

Every action is logged:

```python
@dataclass
class AuditEntry:
    id: UUID
    timestamp: datetime
    scan_id: UUID
    agent: AgentType
    action: str
    target: str
    input_data: dict
    output_data: dict
    status: str  # SUCCESS | FAILURE | SKIPPED
    error: Optional[str]
    user_approved: bool
    execution_time_ms: int
```

---

## 8. TECHNOLOGY STACK SUMMARY

| Component | Technology | Purpose |
|-----------|------------|---------|
| **API** | FastAPI | REST + WebSocket API |
| **Database** | PostgreSQL 16 | Primary data store |
| **Cache** | Redis | Session, queue, cache |
| **Vector DB** | Qdrant | RAG, embeddings |
| **LLM** | Ollama | Local LLM inference |
| **Frontend** | React + TypeScript | Web UI |
| **CLI** | Python + Click | Command line |
| **Container** | Docker + Compose | Deployment |
| **MCP** | JSON-RPC 2.0 | Tool communication |