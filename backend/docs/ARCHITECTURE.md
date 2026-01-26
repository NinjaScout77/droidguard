# Architecture

System design and data flow for DroidGuard AI v2.0.

## Table of Contents

- [System Overview](#system-overview)
- [Agent Architecture](#agent-architecture)
- [Data Flow](#data-flow)
- [Component Details](#component-details)
- [Scalability](#scalability)
- [Security Architecture](#security-architecture)

## System Overview

DroidGuard AI v2.0 is built on a multi-agent architecture where specialized AI agents autonomously perform security testing tasks with intelligent handoffs and user approval gates.

### High-Level Architecture

```mermaid
C4Context
    title System Context Diagram - DroidGuard AI v2.0

    Person(user, "Security Tester", "Bug bounty hunter, pentester")
    System(droidguard, "DroidGuard AI", "Autonomous Android Security Testing Platform")

    System_Ext(ollama, "Ollama", "Local LLM inference")
    System_Ext(android, "Android Device", "Physical device or emulator")
    System_Ext(tools, "Security Tools", "Frida, APKTool, JADX, Semgrep")

    Rel(user, droidguard, "Uses", "REST API/WebSocket")
    Rel(droidguard, ollama, "Queries", "HTTP")
    Rel(droidguard, android, "Tests", "ADB/Frida")
    Rel(droidguard, tools, "Executes", "CLI")
```

### Component Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        CLI[CLI Client]
        WEB[Web Frontend]
        SDK[Python SDK]
    end

    subgraph "API Layer"
        API[FastAPI Server]
        WS[WebSocket Manager]
        AUTH[Auth Middleware]
    end

    subgraph "Orchestration Layer"
        MC[Mission Control]
        DG[Decision Gate]
        EM[Event Emitter]
    end

    subgraph "Agent Layer"
        RA[Recon Agent]
        AA[Attack Agent]
        EA[Exploit Agent]
        RPA[Report Agent]
    end

    subgraph "Service Layer"
        MCP[MCP Router]
        LLM[LLM Client]
        MEM[Memory Manager]
        RAG[RAG Engine]
    end

    subgraph "Tool Layer"
        FRI[Frida Wrapper]
        APK[APKTool Wrapper]
        JAD[JADX Wrapper]
        MOB[MobSF Adapter]
        GHI[Ghidra Adapter]
        AND[Android Dynamic]
    end

    subgraph "Data Layer"
        DB[(PostgreSQL)]
        REDIS[(Redis)]
        QD[(Qdrant)]
        STOR[File Storage]
    end

    CLI --> API
    WEB --> API
    SDK --> API

    API --> AUTH
    AUTH --> MC
    API --> WS
    WS --> EM

    MC --> RA
    MC --> AA
    MC --> EA
    MC --> RPA
    MC --> DG

    RA --> MCP
    AA --> MCP
    EA --> MCP
    RPA --> STOR

    RA --> LLM
    AA --> LLM
    EA --> LLM
    RPA --> LLM

    RA --> MEM
    AA --> MEM
    EA --> MEM

    RA --> RAG
    AA --> RAG

    MCP --> FRI
    MCP --> APK
    MCP --> JAD
    MCP --> MOB
    MCP --> GHI
    MCP --> AND

    FRI --> AND

    API --> DB
    MC --> DB
    RA --> DB
    AA --> DB
    EA --> DB

    API --> REDIS
    LLM --> REDIS

    RAG --> QD
```

## Agent Architecture

### Agent Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Initializing: Create Scan
    Initializing --> Ready: Load Context
    Ready --> Running: Execute

    Running --> Thinking: LLM Query
    Thinking --> ToolUse: Decision
    ToolUse --> Running: Tool Result

    Running --> HandoffPending: Complete
    HandoffPending --> Idle: Next Agent

    Running --> Error: Exception
    Error --> Failed: Retries Exhausted
    Error --> Running: Retry

    HandoffPending --> Completed: Final Agent
    Failed --> [*]
    Completed --> [*]

    note right of Thinking
        Agent uses LLM to:
        - Analyze results
        - Plan next steps
        - Generate exploits
    end note

    note right of ToolUse
        Agent uses MCP tools:
        - Frida hooks
        - Static analysis
        - API testing
    end note
```

### Agent Communication

```mermaid
sequenceDiagram
    participant MC as Mission Control
    participant RA as Recon Agent
    participant MEM as Memory
    participant AA as Attack Agent
    participant DG as Decision Gate
    participant EA as Exploit Agent

    MC->>RA: Initialize(context)
    activate RA
    RA->>MEM: Store(attack_surface)
    RA->>MC: Handoff(to=Attack, data=attack_surface)
    deactivate RA

    MC->>AA: Initialize(attack_surface)
    activate AA
    AA->>AA: Run Tests
    AA->>MEM: Store(findings)
    AA->>MC: Handoff(to=Exploit, data=findings)
    deactivate AA

    MC->>DG: RequestDecisions(findings)
    DG-->>User: Notify
    User->>DG: Submit Decisions
    DG-->>MC: Approved Findings

    MC->>EA: Initialize(approved_findings)
    activate EA
    EA->>EA: Generate PoCs
    EA->>MEM: Store(evidence)
    EA->>MC: Handoff(to=Report, data=evidence)
    deactivate EA

    MC->>ReportAgent: Generate Report
```

## Data Flow

### Scan Lifecycle

```mermaid
flowchart TD
    Start([User Starts Scan]) --> Upload[Upload APK]
    Upload --> CreateScan[Create Scan Record]
    CreateScan --> Queue[Queue for Processing]

    Queue --> Recon[Recon Agent]

    Recon --> Extract[Extract APK]
    Extract --> Manifest[Analyze Manifest]
    Manifest --> Static[Static Analysis]
    Static --> Code[Code Analysis]
    Code --> Tech[Fingerprint Technologies]
    Tech --> APIs[Discover APIs]
    APIs --> Binaries[Analyze Binaries]
    Binaries --> BuildAS[Build Attack Surface]
    BuildAS --> Prioritize[Prioritize Targets]

    Prioritize --> Attack[Attack Agent]

    Attack --> GetTests[Get Tests to Run]
    GetTests --> RunTest[Run Test]
    RunTest --> Detect[Detect Vulnerability?]

    Detect -->|Yes| Assess[Assess Exploitability]
    Detect -->|No| MoreTests{More Tests?}

    Assess --> RecordFinding[Record Finding]
    RecordFinding --> MoreTests

    MoreTests -->|Yes| RunTest
    MoreTests -->|No| Dedup[Deduplicate Findings]

    Dedup --> Decision{Autonomy Level}

    Decision -->|Manual| Gate[Decision Gate]
    Decision -->|Semi-Auto| Gate
    Decision -->|Full-Auto| AutoDecide[Auto-Decide Safe Only]

    Gate --> WaitUser[Wait for User]
    WaitUser --> UserDecides[User Submits Decisions]
    UserDecides --> Exploit[Exploit Agent]

    AutoDecide --> Exploit

    Exploit --> FilterApproved[Filter Approved Findings]
    FilterApproved --> GenPoC{Can Generate PoC?}

    GenPoC -->|Simple PoC| GeneratePoC[Generate Safe PoC]
    GenPoC -->|Offline Guide| GenerateGuide[Generate Exploitation Guide]
    GenPoC -->|Skip| NextFinding

    GeneratePoC --> CollectEvidence[Collect Evidence]
    GenerateGuide --> CollectEvidence

    CollectEvidence --> NextFinding{More Findings?}
    NextFinding -->|Yes| FilterApproved
    NextFinding -->|No| Report[Report Agent]

    Report --> GenMarkdown[Generate Markdown]
    GenMarkdown --> GenHTML[Generate HTML]
    GenHTML --> GenPDF[Generate PDF]
    GenPDF --> GenJSON[Generate JSON]
    GenJSON --> End([Scan Complete])
```

### Decision Gate Flow

```mermaid
sequenceDiagram
    participant AA as Attack Agent
    participant MC as Mission Control
    participant DG as Decision Gate
    participant DB as Database
    participant WS as WebSocket
    participant User

    AA->>MC: Findings Discovered
    MC->>DG: Request Decisions(findings)

    DG->>DB: Update Scan Status (WAITING_USER)
    DG->>DB: Store Metadata

    DG->>WS: Emit Decision Required Event
    WS-->>User: WebSocket Notification

    par Timeout Timer
        DG->>DG: Start Timeout (1 hour)
    and User Action
        User->>WS: Submit Decisions
        WS->>DG: Process Decisions
    end

    alt User Responds
        DG->>DB: Validate Decisions
        DG->>DB: Persist to Findings
        DG->>DB: Update Scan Status (RUNNING)
        DG->>MC: Return Approved Findings
    else Timeout
        DG->>DB: Apply Default (Skip All)
        DG->>DB: Update Scan Status (RUNNING)
        DG->>MC: Return Empty List
    end

    MC->>ExploitAgent: Continue with Approved
```

## Component Details

### Mission Control (Orchestrator)

**Responsibility**: Coordinates agent execution and manages scan lifecycle.

**Key Functions**:
- Agent spawning and initialization
- Context handoff between agents
- Error handling and recovery
- Progress tracking
- Event emission

**State Management**:
```python
class ScanState(Enum):
    PENDING = "pending"
    RUNNING = "running"
    WAITING_USER = "waiting_user"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
```

### MCP (Model Context Protocol) Router

**Responsibility**: Provides unified interface to security tools.

**Architecture**:
```mermaid
graph LR
    Agent[Agent] --> Router[MCP Router]

    Router --> Frida[Frida Wrapper]
    Router --> APKTool[APKTool Wrapper]
    Router --> JADX[JADX Wrapper]
    Router --> MobSF[MobSF Adapter]
    Router --> Android[Android Dynamic]
    Router --> Ghidra[Ghidra Adapter]

    Frida --> Device[Android Device]
    APKTool --> APK[APK File]
    JADX --> APK
    MobSF --> MobSFAPI[MobSF API]
    Android --> Device
    Ghidra --> Binary[Native Binary]
```

**Tool Selection**:
1. Agent specifies desired capability (e.g., "hook_method")
2. Router selects appropriate tool
3. Executes via wrapper/adapter
4. Returns standardized result

### Memory Manager

**Responsibility**: Manages agent context and conversation history.

**Memory Types**:
- **Short-term**: Current scan context
- **Working**: Agent-specific state
- **Long-term**: Cross-scan learnings (RAG)

**Context Window Management**:
```python
class MemoryManager:
    def __init__(self, max_tokens=8192):
        self.short_term = []  # Recent context
        self.working = {}      # Agent state
        self.summaries = []    # Compressed history

    def get_context(self, agent_id, max_tokens):
        # Retrieve relevant context within token budget
        # Priority: working > recent > summaries
        ...
```

### RAG Engine (Optional)

**Responsibility**: Provides knowledge-enhanced responses.

**Knowledge Sources**:
- HackerOne reports (real-world exploits)
- OWASP testing guides
- CVE databases
- Previous scan findings

**Query Flow**:
```mermaid
graph LR
    Agent[Agent Query] --> Embed[Embed Query]
    Embed --> Search[Vector Search]
    Search --> Qdrant[(Qdrant)]
    Qdrant --> Results[Top-K Results]
    Results --> Rerank[Rerank by Relevance]
    Rerank --> Context[Augmented Context]
    Context --> Agent
```

## Scalability

### Horizontal Scaling

```mermaid
graph TB
    LB[Load Balancer] --> API1[API Server 1]
    LB --> API2[API Server 2]
    LB --> API3[API Server 3]

    API1 --> DB[(PostgreSQL Primary)]
    API2 --> DB
    API3 --> DB

    DB --> Replica1[(Replica 1)]
    DB --> Replica2[(Replica 2)]

    API1 --> Redis[(Redis Cluster)]
    API2 --> Redis
    API3 --> Redis

    API1 --> Queue[Task Queue]
    API2 --> Queue
    API3 --> Queue

    Queue --> Worker1[Worker 1]
    Queue --> Worker2[Worker 2]
    Queue --> Worker3[Worker 3]
```

### Concurrent Scans

**Architecture**:
- Each scan runs in isolated async task
- Shared resource pools (DB connections, Redis, MCP tools)
- Per-scan rate limiting
- Configurable max concurrent scans

**Limits**:
```python
MAX_CONCURRENT_SCANS = 10
MAX_DB_CONNECTIONS = 20
MAX_REDIS_CONNECTIONS = 10
LLM_REQUESTS_PER_MINUTE = 20
```

## Security Architecture

### Authentication & Authorization

```mermaid
graph LR
    Client[Client] --> Auth[Auth Endpoint]
    Auth --> Validate[Validate Credentials]
    Validate --> JWT[Generate JWT]
    JWT --> Client

    Client --> Protected[Protected Endpoint]
    Protected --> VerifyJWT[Verify JWT]
    VerifyJWT --> CheckPerms[Check Permissions]
    CheckPerms --> RBAC[Team-Based Access]
    RBAC --> Allow[Allow Request]
```

**RBAC Model**:
- **User**: Belongs to Team
- **Team**: Has Scans
- **Permissions**: Users can only access their team's scans

### Data Security

**At Rest**:
- Database: PostgreSQL with encryption at rest
- File storage: Encrypted APKs and reports
- Secrets: Environment variables, never in code

**In Transit**:
- HTTPS/WSS for all client communication
- JWT tokens with expiry
- CORS configured

**Audit Trail**:
- All scan actions logged
- User decisions recorded
- Tool executions tracked

### Exploitation Safety

**Tiered System**:
- **Tier 0**: Detection only (no PoC)
- **Tier 1-2**: Safe PoC generation (read-only)
- **Tier 3-4**: Offline guide only (manual exploitation)

**User Approval**:
- Required before any tier 1+ exploitation
- Timeout defaults to "skip all"
- Full audit trail

## Technology Stack

### Backend
- **Framework**: FastAPI 0.109+
- **Language**: Python 3.11+
- **Async**: asyncio, httpx, aioredis
- **ORM**: SQLAlchemy 2.0 (async)
- **Migrations**: Alembic

### Frontend
- **Framework**: Next.js 14 / Vite + React
- **Language**: TypeScript
- **State**: Zustand / Redux
- **WebSocket**: socket.io-client

### Database
- **Primary**: PostgreSQL 14+ (JSONB support)
- **Cache**: Redis 6+
- **Vector**: Qdrant (for RAG)

### AI/ML
- **LLM**: Ollama (qwen2.5-coder:7b/14b)
- **Embeddings**: sentence-transformers
- **Agent Framework**: Custom (LangChain-inspired)

### Security Tools
- **Dynamic**: Frida 16+
- **Static**: APKTool, JADX, Semgrep
- **Fuzzing**: Nuclei
- **Platform**: Android SDK, ADB

## Performance Characteristics

### Benchmarks

| Operation | Time | Notes |
|-----------|------|-------|
| APK Upload | 1-5s | 50-200MB APK |
| Static Analysis | 30-120s | Depends on APK size |
| Single Test | 5-30s | Dynamic testing |
| Full Scan | 15-45min | Varies by autonomy |
| Report Generation | 10-30s | All formats |

### Bottlenecks

1. **LLM Inference**: ~5-10s per query (local)
2. **Dynamic Testing**: ~10-20s per test (Frida overhead)
3. **Static Analysis**: ~1-2min for large APKs (JADX)

### Optimization Strategies

- **Caching**: Redis for LLM responses, static analysis results
- **Parallel Testing**: Run independent tests concurrently
- **Incremental Scans**: Re-use unchanged analysis
- **Model Quantization**: Use 4-bit models for faster inference

---

**Next**: [Agents](AGENTS.md) - Detailed agent behavior and capabilities
