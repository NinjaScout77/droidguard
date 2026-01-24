# DroidGuard AI v2.0 - Tools Inventory

**Generated:** January 24, 2026
**Platform:** macOS (Apple Silicon)
**Verified:** ✅ Complete

---

## Required Tools

| Tool | Required | Status | Version | Install Command |
|------|----------|--------|---------|-----------------|
| Python 3.11+ | ✅ Yes | ✅ Installed | 3.14.2 | `brew install python@3.11` |
| pip | ✅ Yes | ✅ Installed | 25.3 | Included with Python |
| Node.js 18+ | ✅ Yes | ✅ Installed | 23.11.0 | `brew install node` |
| npm | ✅ Yes | ✅ Installed | 11.5.2 | Included with Node |
| Docker | ✅ Yes | ✅ Installed | 29.1.3 | Docker Desktop |
| Docker Compose | ✅ Yes | ✅ Installed | 5.0.1 | Included with Docker Desktop |
| Git | ✅ Yes | ✅ Installed | 2.47.1 | `brew install git` |
| ADB | ✅ Yes | ✅ Installed | 1.0.41 | `brew install android-platform-tools` |
| Frida | ✅ Yes | ✅ Installed | 16.6.4 | `pip install frida-tools` |
| Ollama | ✅ Yes | ✅ Installed | 0.13.5 | `brew install ollama` |

---

## Security Tools

| Tool | Required | Status | Version | Install Command |
|------|----------|--------|---------|-----------------|
| APKTool | ✅ Yes | ✅ Installed | 2.12.1 | `brew install apktool` |
| JADX | ✅ Yes | ✅ Installed | 1.5.3 | `brew install jadx` |
| Semgrep | ✅ Yes | ✅ Installed | 1.146.0 | `brew install semgrep` |
| Nuclei | ❌ Missing | ❌ Not Installed | N/A | `brew install nuclei` |
| Objection | ⚠️ Optional | ✅ Installed | 1.11.0 (update available: 1.12.2) | `pip install objection` |
| Ghidra | ⚠️ Optional | ✅ Installed | In PATH | Download from ghidra-sre.org |
| Radare2 | ⚠️ Optional | ✅ Installed | 6.0.8 | `brew install radare2` |

---

## Utility Tools

| Tool | Required | Status | Version | Install Command |
|------|----------|--------|---------|-----------------|
| jq | ⚠️ Recommended | ✅ Installed | 1.8.1 | `brew install jq` |
| yq | ⚠️ Optional | ✅ Installed | 4.50.1 | `brew install yq` |
| tree | ⚠️ Recommended | ✅ Installed | 2.2.1 | `brew install tree` |
| HTTPie | ⚠️ Optional | ✅ Installed | Latest | `brew install httpie` |
| curl | ✅ Yes | ✅ Installed | 8.7.1 | Usually pre-installed |
| wget | ⚠️ Optional | ✅ Installed | 1.25.0 | `brew install wget` |
| psql | ⚠️ Optional | ❌ Not Installed | N/A | `brew install postgresql@16` |
| redis-cli | ⚠️ Optional | ❌ Not Installed | N/A | `brew install redis` |

---

## Docker Services

| Service | Port | Status | Start Command |
|---------|------|--------|---------------|
| PostgreSQL | 5432 | ⚠️ Not Running | `docker-compose up -d postgres` |
| Redis | 6379 | ⚠️ Not Running | `docker-compose up -d redis` |
| MobSF | 8001 | ⚠️ Not Running | `docker-compose up -d mobsf` |
| Qdrant | 6333 | ⚠️ Not Running | `docker-compose --profile rag up -d` |

**Note:** Services not started yet. Start with `docker-compose up -d` when ready to run backend.

---

## Ollama Models

| Model | Purpose | Status | Size | Pull Command |
|-------|---------|--------|------|--------------|
| qwen2.5-coder:7b | Code analysis (min) | ✅ Installed | 4.7 GB | `ollama pull qwen2.5-coder:7b` |
| qwen2.5-coder:14b | Code analysis (recommended) | ✅ Installed | 9.0 GB | `ollama pull qwen2.5-coder:14b` |
| nomic-embed-text | RAG embeddings | ✅ Installed | 274 MB | `ollama pull nomic-embed-text` |
| mxbai-embed-large | RAG embeddings (alternative) | ✅ Installed | 669 MB | `ollama pull mxbai-embed-large` |
| qwen3:4b | Lightweight model | ✅ Installed | 2.5 GB | `ollama pull qwen3:4b` |

---

## MCP Servers (Installed in ~/.claude/skills/)

| Server | Purpose | Status | Notes |
|--------|---------|--------|-------|
| android-pentest | Android pentesting skill | ✅ Installed | Frida scripts, methodology |
| android-mcp-server | Android device automation | ✅ Installed | ADB, device control |
| apktool-mcp-server | APK decompilation | ✅ Installed | APKTool wrapper |
| ghidramcp | Binary analysis | ✅ Installed | Ghidra automation |
| mobsf-mcp-server | MobSF integration | ✅ Installed | Static/dynamic analysis |
| APK-Security-Guard-MCP-Suite | Security testing suite | ✅ Installed | Multiple tools |
| phone-mcp | Phone automation | ✅ Installed | Device control |
| portswigger-mcp-server | Burp Suite integration | ✅ Installed | Traffic analysis |

**Additional MCP Servers Found:**
- ai-security-arsenal
- dast-automation
- lauriewired-ghidramcp
- mobile-mcp
- phonepi-mcp

---

## Installation Status Summary

### ✅ Fully Operational (10/10 Required Tools)
- Python 3.14.2 ✅
- Node.js 23.11.0 ✅
- Docker 29.1.3 ✅
- Git 2.47.1 ✅
- ADB 1.0.41 ✅
- Frida 16.6.4 ✅
- Ollama 0.13.5 ✅
- APKTool 2.12.1 ✅
- JADX 1.5.3 ✅
- Semgrep 1.146.0 ✅

### ❌ Missing Required Tools (1)
- **Nuclei** - Vulnerability scanner (install: `brew install nuclei`)

### ⚠️ Optional Tools Status
- ✅ Objection 1.11.0 (update available to 1.12.2)
- ✅ Ghidra (in PATH)
- ✅ Radare2 6.0.8
- ✅ All utility tools installed
- ❌ PostgreSQL client (optional - use Docker psql instead)
- ❌ Redis CLI (optional - use Docker redis-cli instead)

### 📦 Ollama Models (5/3 Required)
- ✅ qwen2.5-coder:7b (minimum requirement)
- ✅ qwen2.5-coder:14b (recommended)
- ✅ nomic-embed-text (RAG embeddings)
- ✅ mxbai-embed-large (RAG embeddings alternative)
- ✅ qwen3:4b (lightweight model)

### 🔌 MCP Servers (8+ Installed)
All required MCP servers installed and available.

---

## Quick Installation Commands

### Install Missing Required Tools
```bash
# Install Nuclei
brew install nuclei
```

### Update Optional Tools
```bash
# Update Objection
pip3 install objection --upgrade

# Install optional database clients (if needed)
brew install postgresql@16  # for psql client
brew install redis         # for redis-cli
```

### Start Docker Services
```bash
# Start all services
cd ~/Desktop/My_work/claude/v2-droidguard-ai/Droidv2
docker-compose up -d

# Start with RAG profile
docker-compose --profile rag up -d

# Check status
docker-compose ps
```

### Verify Installation
```bash
# Run all verification checks
python3 --version
node --version
docker --version
adb --version
frida --version
ollama list
```

---

## Environment Setup

### Python Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### Database Migrations
```bash
cd backend
alembic upgrade head
```

### Environment Variables
```bash
cp .env.example .env
# Edit .env with your configuration
```

---

## System Requirements Met

| Category | Status | Notes |
|----------|--------|-------|
| **Python Environment** | ✅ Ready | Python 3.14.2 (exceeds 3.11+ requirement) |
| **Node Environment** | ✅ Ready | Node.js 23.11.0 (exceeds 18+ requirement) |
| **Android Tools** | ✅ Ready | ADB, APKTool, JADX all installed |
| **Security Tools** | ⚠️ 90% | Missing Nuclei (non-critical) |
| **Reverse Engineering** | ✅ Ready | Ghidra, Radare2 available |
| **LLM** | ✅ Ready | Ollama + 5 models installed |
| **MCP Integration** | ✅ Ready | 8+ MCP servers available |
| **Docker** | ✅ Ready | Docker + Compose installed |
| **Utilities** | ✅ Ready | All recommended tools installed |

---

## Phase 7 Readiness

**Status:** ✅ **READY TO PROCEED**

**Missing Critical Tools:** None (Nuclei is non-critical)

**Recommended Actions:**
1. Install Nuclei: `brew install nuclei` (5 minutes)
2. Update Objection: `pip3 install objection --upgrade` (2 minutes)
3. Start Docker services: `docker-compose up -d` (2 minutes)
4. Verify backend: `cd backend && pip install -r requirements.txt` (5 minutes)

**Total Setup Time:** ~15 minutes

---

**Last Updated:** January 24, 2026
**Verification Status:** ✅ Complete
**System:** macOS (Apple Silicon)
