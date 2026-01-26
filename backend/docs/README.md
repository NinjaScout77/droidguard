# DroidGuard AI v2.0 Documentation

**Autonomous Android Security Testing Platform**

DroidGuard AI v2.0 is an agentic, multi-agent platform that autonomously discovers and exploits vulnerabilities in Android applications, APIs, and native binaries using specialized AI agents with intelligent handoffs and user approval gates.

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- PostgreSQL 14+
- Redis 6+
- Android SDK (ADB)
- Ollama with qwen2.5-coder:7b model

### Installation (5 minutes)

```bash
# Clone repository
git clone https://github.com/droidguard-ai/droidguard-v2.git
cd droidguard-v2

# Setup backend
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Initialize database
alembic upgrade head

# Start server
uvicorn app.main:app --reload --port 8000
```

### First Scan (2 minutes)

```bash
# Upload an APK
curl -X POST http://localhost:8000/api/v1/apks \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@app.apk"

# Start scan
curl -X POST http://localhost:8000/api/v1/scans \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "apk_id": "APK_ID",
    "device_id": "DEVICE_ID",
    "autonomy_level": "semi-auto",
    "categories": ["STORAGE", "NETWORK", "CRYPTO"]
  }'
```

## 📚 Documentation Index

### Getting Started
- **[Installation Guide](INSTALLATION.md)** - Detailed setup for all components
- **[Quick Start Tutorial](tutorials/QUICKSTART.md)** - Your first vulnerability scan
- **[Configuration](CONFIGURATION.md)** - Environment variables and settings

### Core Concepts
- **[Architecture](ARCHITECTURE.md)** - System design and data flow
- **[Agents](AGENTS.md)** - AI agent behavior and capabilities
- **[Autonomy Levels](concepts/AUTONOMY.md)** - Manual, Semi-Auto, Full-Auto modes
- **[User Decision Gate](concepts/DECISION_GATE.md)** - Pre-exploitation approval

### API & Integration
- **[REST API](API.md)** - Complete API reference
- **[WebSocket Events](api/WEBSOCKET.md)** - Real-time scan updates
- **[CLI Reference](CLI.md)** - Command-line interface
- **[SDK Usage](sdk/PYTHON.md)** - Python SDK integration

### Advanced Topics
- **[RAG Integration](rag/README.md)** - Knowledge-enhanced testing
- **[MCP Tools](mcp/README.md)** - Tool adapter system
- **[Agent Memory](concepts/MEMORY.md)** - Context management
- **[Custom Categories](advanced/CATEGORIES.md)** - Extend testing scope

### Operations
- **[Deployment](ops/DEPLOYMENT.md)** - Production deployment guide
- **[Security](ops/SECURITY.md)** - Security best practices
- **[Monitoring](ops/MONITORING.md)** - Observability and metrics
- **[Troubleshooting](ops/TROUBLESHOOTING.md)** - Common issues

## 🎯 Key Features

### Autonomous Testing
- **4 Specialized Agents**: Recon → Attack → Exploit → Report
- **Intelligent Handoffs**: Agents pass context seamlessly
- **User Approval Gate**: Review findings before exploitation
- **Continuous Learning**: RAG-enhanced knowledge base

### Comprehensive Coverage
- **8 Vulnerability Categories**: STORAGE, PLATFORM, NETWORK, CRYPTO, AUTH, CODE, API, RESILIENCE
- **Static Analysis**: Manifest, bytecode, native binaries
- **Dynamic Analysis**: Runtime instrumentation with Frida
- **API Testing**: Endpoint discovery and fuzzing
- **Binary Analysis**: Ghidra integration (optional)

### Production Ready
- **Multi-Tenancy**: Team-based access control
- **WebSocket Events**: Real-time progress updates
- **Audit Logging**: Complete action history
- **Rate Limiting**: Prevents abuse
- **Report Generation**: Markdown, HTML, PDF, JSON

## 🏗️ System Architecture

```mermaid
graph TB
    CLI[CLI/Frontend] -->|REST/WebSocket| API[FastAPI Backend]
    API --> MC[Mission Control]
    MC --> RA[Recon Agent]
    MC --> AA[Attack Agent]
    MC --> EA[Exploit Agent]
    MC --> RPA[Report Agent]

    MC -->|User Decisions| DG[Decision Gate]

    RA -->|MCP Tools| MCP[MCP Router]
    AA -->|MCP Tools| MCP
    EA -->|MCP Tools| MCP

    MCP --> APK[APKTool]
    MCP --> FRI[Frida]
    MCP --> MOB[MobSF]
    MCP --> AND[Android Dynamic]

    RA -->|RAG Query| RAG[RAG Engine]
    AA -->|RAG Query| RAG

    API --> DB[(PostgreSQL)]
    API --> RED[(Redis)]
    RAG --> QD[(Qdrant)]
```

## 📊 Workflow Example

```mermaid
sequenceDiagram
    participant User
    participant API
    participant MissionControl
    participant ReconAgent
    participant AttackAgent
    participant ExploitAgent
    participant DecisionGate

    User->>API: Start Scan (semi-auto)
    API->>MissionControl: Create Scan
    MissionControl->>ReconAgent: Execute
    ReconAgent->>ReconAgent: Static Analysis
    ReconAgent->>ReconAgent: Build Attack Surface
    ReconAgent-->>MissionControl: Attack Surface

    MissionControl->>AttackAgent: Execute
    AttackAgent->>AttackAgent: Detect Vulnerabilities
    AttackAgent-->>MissionControl: Findings

    MissionControl->>DecisionGate: Request User Decisions
    DecisionGate-->>User: Notify (WebSocket)
    User->>DecisionGate: Submit Decisions

    MissionControl->>ExploitAgent: Execute (approved only)
    ExploitAgent->>ExploitAgent: Generate PoCs
    ExploitAgent-->>MissionControl: Evidence

    MissionControl->>ReportAgent: Generate Report
    ReportAgent-->>User: Final Report
```

## 🔒 Security & Ethics

### Designed for Authorized Testing
- **User Approval Required**: Pre-exploitation decision gate
- **Tiered Exploitation**: Safe PoCs → Offline guides only
- **Audit Trail**: Every action logged
- **Rate Limiting**: Prevents abuse

### Use Cases
✅ Bug bounty programs
✅ Internal security audits
✅ CI/CD security gates
✅ Penetration testing engagements

❌ Unauthorized testing
❌ Malicious use
❌ Production exploitation

## 📈 Performance

- **APK Analysis**: 2-5 minutes (static)
- **Dynamic Testing**: 5-15 minutes (per category)
- **Full Scan**: 15-45 minutes (depends on autonomy level)
- **Concurrent Scans**: Up to 10 (configurable)

## 🤝 Contributing

See [CONTRIBUTING.md](../CONTRIBUTING.md) for development guidelines.

## 📄 License

See [LICENSE](../LICENSE) for licensing information.

## 🆘 Support

- **Documentation**: https://docs.droidguard.ai
- **Issues**: https://github.com/droidguard-ai/droidguard-v2/issues
- **Discussions**: https://github.com/droidguard-ai/droidguard-v2/discussions
- **Email**: support@droidguard.ai

## 🗺️ Roadmap

### v2.1 (Q2 2026)
- [ ] iOS support
- [ ] Cloud scanning service
- [ ] Plugin marketplace

### v2.2 (Q3 2026)
- [ ] ML-powered exploit generation
- [ ] Advanced binary analysis
- [ ] Multi-device orchestration

---

**Built with ❤️ by the DroidGuard AI team**
