# DroidGuard AI v2.0 - Installation Guide

## Document Metadata
```yaml
Version: 2.0.0
Last Updated: 2026-01-24
Status: APPROVED
Primary Platform: macOS (Apple Silicon / Intel)
Also Supports: Ubuntu 22.04+, Windows 11 (WSL2)
```

---

## TABLE OF CONTENTS

1. [Prerequisites](#1-prerequisites)
2. [macOS Installation](#2-macos-installation)
3. [Ubuntu/Linux Installation](#3-ubuntulinux-installation)
4. [Windows (WSL2) Installation](#4-windows-wsl2-installation)
5. [MCP Server Configuration](#5-mcp-server-configuration)
6. [Docker Services Setup](#6-docker-services-setup)
7. [Android Device Setup](#7-android-device-setup)
8. [Verification Checklist](#8-verification-checklist)
9. [Troubleshooting](#9-troubleshooting)

---

## 1. PREREQUISITES

### Hardware Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 4 cores | 8+ cores |
| RAM | 16 GB | 32 GB |
| Storage | 50 GB free | 100 GB SSD |
| GPU | Not required | NVIDIA GPU (for faster LLM) |

### Software Requirements

| Software | Version | Purpose |
|----------|---------|---------|
| Python | 3.11+ | Backend, MCP servers |
| Node.js | 20+ | Frontend, some MCP servers |
| Docker | 24+ | PostgreSQL, Redis, MobSF |
| ADB | Latest | Android device communication |
| Git | Latest | Version control |

### Android Device Requirements

- Android 7.0+ (API 24+)
- USB debugging enabled
- For dynamic analysis: **Rooted device** or **Emulator**
- Recommended: Android 11-13 for best Frida compatibility

---

## 2. MACOS INSTALLATION

### 2.1 Install Homebrew (if not installed)
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### 2.2 Install Core Dependencies
```bash
# Update Homebrew
brew update

# Install Python 3.11+
brew install python@3.11

# Install Node.js 20+
brew install node@20

# Install Docker Desktop
brew install --cask docker

# Install Git
brew install git

# Install Android Platform Tools (ADB)
brew install --cask android-platform-tools

# Install Java (required for some tools)
brew install openjdk@17
```

### 2.3 Install Security Testing Tools

```bash
# ============================================
# JADX - Java Decompiler (REQUIRED)
# ============================================
brew install jadx

# Verify installation
jadx --version

# ============================================
# APKTOOL - APK Decompiler/Rebuilder (REQUIRED)
# ============================================
brew install apktool

# Verify installation
apktool --version

# ============================================
# FRIDA - Dynamic Instrumentation (REQUIRED)
# ============================================
pip3 install frida-tools

# Verify installation
frida --version

# ============================================
# SEMGREP - Static Analysis (REQUIRED)
# ============================================
brew install semgrep
# or: pip3 install semgrep

# Verify installation
semgrep --version

# ============================================
# NUCLEI - Vulnerability Scanner (REQUIRED)
# ============================================
brew install nuclei

# Verify installation
nuclei --version

# ============================================
# GHIDRA - Binary Analysis (OPTIONAL)
# ============================================
# Download from: https://ghidra-sre.org/
# Extract to /Applications/ghidra

# Set environment variable (add to ~/.zshrc)
echo 'export GHIDRA_INSTALL_DIR="/Applications/ghidra"' >> ~/.zshrc
source ~/.zshrc
```

### 2.4 Install Ollama (LLM - REQUIRED)

```bash
# Install Ollama
brew install ollama

# Start Ollama service
brew services start ollama

# Pull the recommended model (choose one)
ollama pull qwen2.5-coder:7b      # Minimum (7GB RAM)
ollama pull qwen2.5-coder:14b     # Recommended (14GB RAM)
ollama pull qwen2.5-coder:32b     # Best quality (32GB RAM)

# Verify Ollama is running
curl http://localhost:11434/api/tags
```

### 2.5 Install Frida Server on Android Device

```bash
# Check your device architecture
adb shell getprop ro.product.cpu.abi
# Output: arm64-v8a, armeabi-v7a, x86, or x86_64

# Download matching frida-server from:
# https://github.com/frida/frida/releases

# For ARM64 (most modern devices):
cd ~/Downloads
curl -LO https://github.com/frida/frida/releases/download/16.1.11/frida-server-16.1.11-android-arm64.xz
unxz frida-server-16.1.11-android-arm64.xz
mv frida-server-16.1.11-android-arm64 frida-server

# Push to device (requires root)
adb root
adb push frida-server /data/local/tmp/
adb shell chmod 755 /data/local/tmp/frida-server

# Start frida-server (run this before each session)
adb shell "/data/local/tmp/frida-server &"

# Verify connection
frida-ps -U
```

### 2.6 Clone and Setup DroidGuard AI

```bash
# Clone repository
git clone https://github.com/your-org/droidguard-ai.git
cd droidguard-ai

# Create Python virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r backend/requirements.txt

# Install frontend dependencies
cd frontend
npm install
cd ..

# Copy environment file
cp .env.example .env

# Edit .env with your settings
nano .env  # or use your preferred editor
```

---

## 3. UBUNTU/LINUX INSTALLATION

### 3.1 Install Core Dependencies

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python 3.11+
sudo apt install -y python3.11 python3.11-venv python3-pip

# Install Node.js 20+
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

# Install Docker
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
# Log out and back in for group changes

# Install Docker Compose
sudo apt install -y docker-compose-plugin

# Install Git
sudo apt install -y git

# Install Java
sudo apt install -y openjdk-17-jdk

# Install ADB
sudo apt install -y android-tools-adb android-tools-fastboot
```

### 3.2 Install Security Testing Tools

```bash
# JADX
sudo apt install -y jadx
# Or download from GitHub releases

# APKTOOL
sudo apt install -y apktool
# Or download from: https://ibotpeaches.github.io/Apktool/

# FRIDA
pip3 install frida-tools

# SEMGREP
pip3 install semgrep

# NUCLEI
# Download from GitHub releases
curl -LO https://github.com/projectdiscovery/nuclei/releases/download/v3.1.0/nuclei_3.1.0_linux_amd64.zip
unzip nuclei_3.1.0_linux_amd64.zip
sudo mv nuclei /usr/local/bin/

# GHIDRA (Optional)
# Download from https://ghidra-sre.org/
# Extract to /opt/ghidra
echo 'export GHIDRA_INSTALL_DIR="/opt/ghidra"' >> ~/.bashrc
source ~/.bashrc
```

### 3.3 Install Ollama (Linux)

```bash
curl -fsSL https://ollama.com/install.sh | sh

# Start Ollama
ollama serve &

# Pull model
ollama pull qwen2.5-coder:7b
```

---

## 4. WINDOWS (WSL2) INSTALLATION

### 4.1 Enable WSL2

```powershell
# Run in PowerShell as Administrator
wsl --install -d Ubuntu-22.04

# Restart computer, then open Ubuntu terminal
```

### 4.2 Install Dependencies in WSL2

Follow the **Ubuntu/Linux Installation** section above.

### 4.3 Additional Windows Setup

```powershell
# Install Docker Desktop for Windows
# Download from: https://www.docker.com/products/docker-desktop

# Enable WSL2 backend in Docker Desktop settings

# Install ADB for Windows
# Download from: https://developer.android.com/studio/releases/platform-tools
# Add to PATH
```

### 4.4 USB Device Access in WSL2

```powershell
# Install usbipd-win (Windows side)
winget install usbipd

# Attach Android device to WSL2
usbipd wsl list
usbipd wsl attach --busid <BUSID>
```

---

## 5. MCP SERVER CONFIGURATION

### 5.1 Automatic Configuration (Recommended)

We provide a setup script that automatically configures Claude Desktop/Code:

```bash
cd droidguard-ai-v2/config

# Make script executable
chmod +x setup_mcp.sh

# Run setup
./setup_mcp.sh
```

This script will:
1. Backup your existing Claude config
2. Install the new MCP configuration
3. Verify all MCP server paths exist
4. Check that CLI tools are installed

### 5.2 Manual Configuration

If you prefer manual setup, copy the config file:

```bash
# Backup existing config
cp ~/Library/Application\ Support/Claude/claude_desktop_config.json \
   ~/Library/Application\ Support/Claude/claude_desktop_config.backup.json

# Copy new config
cp droidguard-ai-v2/config/claude_desktop_config.json \
   ~/Library/Application\ Support/Claude/claude_desktop_config.json
```

### 5.3 Your MCP Configuration File

Location: `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "android-mcp": {
      "command": "/Users/pradeepsuvarna/.claude/skills/android-mcp-server/venv/bin/python",
      "args": ["/Users/pradeepsuvarna/.claude/skills/android-mcp-server/main.py"]
    },
    "mobsf-mcp": {
      "command": "node",
      "args": ["/Users/pradeepsuvarna/.claude/skills/mobsf-mcp-server/index.js"],
      "env": {
        "MOBSF_URL": "http://localhost:8001"
      }
    },
    "apktool-mcp": {
      "command": "/Users/pradeepsuvarna/.claude/skills/apktool-mcp-server/venv/bin/python",
      "args": ["/Users/pradeepsuvarna/.claude/skills/apktool-mcp-server/main.py"]
    },
    "ghidra-mcp": {
      "command": "/Users/pradeepsuvarna/.claude/skills/lauriewired-ghidramcp/venv/bin/python",
      "args": ["-m", "ghidra_mcp"],
      "env": {
        "GHIDRA_MCP_HOST": "127.0.0.1",
        "GHIDRA_MCP_PORT": "8080"
      }
    },
    "apk-security-guard": {
      "command": "/Users/pradeepsuvarna/.claude/skills/APK-Security-Guard-MCP-Suite/venv/bin/python",
      "args": ["/Users/pradeepsuvarna/.claude/skills/APK-Security-Guard-MCP-Suite/main.py"]
    },
    "mobile-mcp": {
      "command": "node",
      "args": ["/Users/pradeepsuvarna/.claude/skills/mobile-mcp/index.js"]
    },
    "phone-mcp": {
      "command": "/Users/pradeepsuvarna/.claude/skills/phone-mcp/venv/bin/python",
      "args": ["/Users/pradeepsuvarna/.claude/skills/phone-mcp/main.py"]
    }
  }
}
```

### 5.4 Your Installed MCP Servers

Based on your setup, create/update `~/.claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "android-mcp": {
      "command": "/Users/pradeepsuvarna/.claude/skills/android-mcp-server/venv/bin/python",
      "args": ["/Users/pradeepsuvarna/.claude/skills/android-mcp-server/main.py"],
      "env": {}
    },
    "mobsf-mcp": {
      "command": "node",
      "args": ["/Users/pradeepsuvarna/.claude/skills/mobsf-mcp-server/index.js"],
      "env": {
        "MOBSF_URL": "http://localhost:8001",
        "MOBSF_API_KEY": ""
      }
    },
    "apktool-mcp": {
      "command": "/Users/pradeepsuvarna/.claude/skills/apktool-mcp-server/venv/bin/python",
      "args": ["/Users/pradeepsuvarna/.claude/skills/apktool-mcp-server/main.py"],
      "env": {}
    },
    "ghidra-mcp": {
      "command": "/Users/pradeepsuvarna/.claude/skills/ghidramcp/venv/bin/python",
      "args": ["/Users/pradeepsuvarna/.claude/skills/ghidramcp/bridge.py"],
      "env": {
        "GHIDRA_INSTALL_DIR": "/Applications/ghidra"
      }
    },
    "apk-security-guard": {
      "command": "/Users/pradeepsuvarna/.claude/skills/APK-Security-Guard-MCP-Suite/venv/bin/python",
      "args": ["/Users/pradeepsuvarna/.claude/skills/APK-Security-Guard-MCP-Suite/main.py"],
      "env": {}
    },
    "mobile-mcp": {
      "command": "node",
      "args": ["/Users/pradeepsuvarna/.claude/skills/mobile-mcp/index.js"],
      "env": {}
    },
    "phone-mcp": {
      "command": "/Users/pradeepsuvarna/.claude/skills/phone-mcp/venv/bin/python",
      "args": ["/Users/pradeepsuvarna/.claude/skills/phone-mcp/main.py"],
      "env": {}
    },
    "phonepi-mcp": {
      "command": "node",
      "args": ["/Users/pradeepsuvarna/.claude/skills/phonepi-mcp/server/index.js"],
      "env": {}
    }
  }
}
```

### 5.2 MCP Servers Still Needed

These need to be created/configured (Claude Code will help build wrappers):

| MCP Server | Status | Action |
|------------|--------|--------|
| frida-mcp | ❌ Missing | Claude Code creates wrapper using `frida-tools` |
| jadx-mcp | ❌ Missing | Claude Code creates wrapper using `jadx` CLI |
| semgrep-mcp | ❌ Missing | Claude Code creates wrapper using `semgrep` |
| nuclei-mcp | ❌ Missing | Claude Code creates wrapper using `nuclei` |
| burp-mcp | ⚠️ Partial | Load JAR in Burp Suite Extensions |

### 5.3 Burp Suite MCP Setup

```bash
# Your Burp MCP JAR location:
# /Users/pradeepsuvarna/.claude/skills/portswigger-mcp-server/build/libs/burp-mcp-all.jar

# Steps:
# 1. Open Burp Suite
# 2. Go to Extensions > Add
# 3. Select "Java" as extension type
# 4. Browse to the JAR file above
# 5. Click "Next" to load
```

---

## 6. DOCKER SERVICES SETUP

### 6.1 Start Required Services

```bash
cd droidguard-ai

# Start core services
docker-compose up -d

# Verify services are running
docker-compose ps

# Expected output:
# NAME                    STATUS
# droidguard-postgres     running (healthy)
# droidguard-redis        running (healthy)
# droidguard-mobsf        running (healthy)
```

### 6.2 Start RAG Services (For HackerOne Reports)

```bash
# Start Qdrant vector database for RAG
docker-compose --profile rag up -d

# Verify Qdrant is running
curl http://localhost:6333/health
```

### 6.3 Service URLs

| Service | URL | Purpose |
|---------|-----|---------|
| PostgreSQL | localhost:5432 | Primary database |
| Redis | localhost:6379 | Cache & queue |
| MobSF | http://localhost:8001 | Static analysis |
| Qdrant | http://localhost:6333 | Vector DB (RAG) |

---

## 7. RAG SETUP (HackerOne Reports & OWASP Knowledge Base)

### 7.1 Embedding Model Selection

For Android security testing with HackerOne reports, we recommend **Sentence Transformers** with `all-mpnet-base-v2`:

| Factor | Ollama `nomic-embed-text` | Sentence Transformers `all-mpnet-base-v2` |
|--------|---------------------------|-------------------------------------------|
| **Quality** | Good | **Better** |
| **Technical Content** | Decent | **Excellent** |
| **Security Terms** | Good | **Best** (SQL injection, XSS, IDOR, etc.) |
| **Android Terms** | Good | **Best** (exported activity, content provider) |
| **Speed** | Fast | Slightly slower |
| **Memory** | ~500MB | ~400MB |
| **Recommendation** | General use | **Security RAG ✅** |

### 7.2 Why `all-mpnet-base-v2` for Security Content?

1. **Better semantic understanding** of technical terms:
   - Vulnerability types: "SQL injection", "XSS", "IDOR", "authentication bypass"
   - Android-specific: "exported activity", "content provider", "intent spoofing", "WebView JavaScript interface"

2. **Trained on diverse sources** including Stack Overflow, technical documentation

3. **768-dimension vectors** - optimal balance of quality and performance

4. **Industry standard** for RAG in security tools

### 7.3 Install Sentence Transformers

```bash
# Install the library
pip install sentence-transformers

# First run will download the model (~400MB)
# Model is cached at: ~/.cache/huggingface/
```

### 7.4 Configure RAG in `.env`

```bash
# ==============================================================================
# RAG - EMBEDDINGS (for HackerOne reports, OWASP knowledge base)
# ==============================================================================
RAG_ENABLED=true

# Recommended: Sentence Transformers (best for security content)
EMBEDDING_PROVIDER=sentence-transformers
EMBEDDING_MODEL=all-mpnet-base-v2

# Alternative: Ollama (simpler setup, slightly lower quality)
# EMBEDDING_PROVIDER=ollama
# EMBEDDING_MODEL=nomic-embed-text
# Pull with: ollama pull nomic-embed-text

# Vector Database
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION=droidguard_knowledge

# Knowledge Sources
HACKERONE_REPORTS_DIR=./data/hackerone_reports
OWASP_KNOWLEDGE_DIR=./data/owasp
```

### 7.5 Create Data Directories

```bash
# Create directories for RAG knowledge sources
mkdir -p data/hackerone_reports
mkdir -p data/owasp

# Place your HackerOne reports (JSON/Markdown) in:
# ./data/hackerone_reports/

# OWASP MASTG/MASVS content goes in:
# ./data/owasp/
```

### 7.6 RAG Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    DroidGuard AI RAG                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────────────┐    ┌─────────────────────────────────┐│
│  │ HackerOne       │    │ Sentence Transformers           ││
│  │ Reports (JSON)  │───▶│ all-mpnet-base-v2               ││
│  └─────────────────┘    │ (Embedding Generation)          ││
│                         └───────────────┬─────────────────┘│
│  ┌─────────────────┐                    │                  │
│  │ OWASP MASTG/    │───▶                ▼                  │
│  │ MASVS Docs      │    ┌─────────────────────────────────┐│
│  └─────────────────┘    │ Qdrant Vector Database          ││
│                         │ (localhost:6333)                ││
│  ┌─────────────────┐    └───────────────┬─────────────────┘│
│  │ Custom Security │───▶                │                  │
│  │ Knowledge       │                    ▼                  │
│  └─────────────────┘    ┌─────────────────────────────────┐│
│                         │ Semantic Search & Retrieval     ││
│                         │ (Similar vulnerabilities,       ││
│                         │  exploitation techniques,       ││
│                         │  remediation guidance)          ││
│                         └─────────────────────────────────┘│
└─────────────────────────────────────────────────────────────┘
```

### 7.7 Verify RAG Setup

```bash
# 1. Check Qdrant is running
curl http://localhost:6333/health
# Expected: {"status":"ok"}

# 2. Test embedding model (Python)
python3 -c "
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-mpnet-base-v2')
embedding = model.encode('SQL injection vulnerability')
print(f'Embedding dimensions: {len(embedding)}')
print('✅ Sentence Transformers working!')
"
# Expected: Embedding dimensions: 768

# 3. Check Qdrant collections (after indexing)
curl http://localhost:6333/collections
```

---

## 7. ANDROID DEVICE SETUP

### 7.1 Enable Developer Options

1. Go to **Settings > About Phone**
2. Tap **Build Number** 7 times
3. Go back to **Settings > Developer Options**
4. Enable **USB Debugging**
5. Enable **Install via USB** (if available)

### 7.2 Connect Device

```bash
# List devices
adb devices

# Should show:
# List of devices attached
# XXXXXXXX    device

# If unauthorized, check device for prompt and accept
```

### 7.3 Setup for Rooted Device (Recommended)

```bash
# Check root access
adb shell su -c "id"
# Should show: uid=0(root)

# Start frida-server
adb shell "su -c '/data/local/tmp/frida-server -D &'"

# Verify Frida connection
frida-ps -U
```

### 7.4 Setup for Non-Rooted Device (Limited)

```bash
# Use Frida gadget injection instead
# This requires repackaging the target APK

# Or use an emulator with root:
# - Android Studio Emulator (Google APIs, not Play Store)
# - Genymotion
```

### 7.5 Recommended Emulator Setup (macOS)

```bash
# Install Android Studio
brew install --cask android-studio

# Create AVD (Android Virtual Device):
# 1. Open Android Studio > Tools > Device Manager
# 2. Create Device > Pixel 6 > Android 13 (API 33) > Google APIs (NOT Play Store)
# 3. Start emulator

# The Google APIs image allows root access
adb root  # Should work on Google APIs emulator
```

---

## 8. VERIFICATION CHECKLIST

### Verified Working Configuration (macOS - 2026-01-24)

Run this script to verify your installation:

```bash
#!/bin/bash
echo "======================================"
echo "DroidGuard AI Installation Verification"
echo "======================================"

echo ""
echo "=== CLI Tools ==="
echo "frida:    $(which frida 2>/dev/null || echo 'NOT FOUND')"
echo "jadx:     $(which jadx 2>/dev/null || echo 'NOT FOUND')"
echo "apktool:  $(which apktool 2>/dev/null || echo 'NOT FOUND')"
echo "semgrep:  $(which semgrep 2>/dev/null || echo 'NOT FOUND')"
echo "nuclei:   $(which nuclei 2>/dev/null || echo 'NOT FOUND')"
echo "adb:      $(which adb 2>/dev/null || echo 'NOT FOUND')"
echo "ollama:   $(which ollama 2>/dev/null || echo 'NOT FOUND')"

echo ""
echo "=== Docker Services ==="
docker-compose ps 2>/dev/null || echo "Run: docker-compose up -d"

echo ""
echo "=== Service Health ==="
echo "PostgreSQL: $(docker exec droidguard-postgres pg_isready -U droidguard 2>/dev/null || echo 'NOT RUNNING')"
echo "Redis:      $(docker exec droidguard-redis redis-cli ping 2>/dev/null || echo 'NOT RUNNING')"
echo "MobSF:      $(curl -s -o /dev/null -w '%{http_code}' http://localhost:8001/api/v1/scans 2>/dev/null || echo 'NOT RUNNING')"

echo ""
echo "=== Ollama ==="
curl -s http://localhost:11434/api/tags | head -c 100 || echo "NOT RUNNING - Start with: ollama serve"

echo ""
echo "=== MCP Servers ==="
echo "Run /mcp in Claude Code to check MCP status"

echo ""
echo "======================================"
```

### Expected Results

| Component | Expected |
|-----------|----------|
| CLI Tools | All paths shown |
| Docker | All 3 containers running |
| PostgreSQL | "accepting connections" |
| Redis | "PONG" |
| MobSF | HTTP 401 (needs API key) |
| Ollama | JSON with models |

---

## 9. TROUBLESHOOTING

### Frida Connection Issues

```bash
# Error: Failed to enumerate processes
# Solution 1: Restart frida-server
adb shell "pkill frida-server"
adb shell "su -c '/data/local/tmp/frida-server -D &'"

# Solution 2: Check SELinux (on some devices)
adb shell "su -c 'setenforce 0'"

# Solution 3: Use different port
adb shell "su -c '/data/local/tmp/frida-server -l 0.0.0.0:27043 &'"
frida-ps -H 127.0.0.1:27043
```

### Docker Services Not Starting

```bash
# Check logs
docker-compose logs postgres
docker-compose logs mobsf

# Reset and restart
docker-compose down -v
docker-compose up -d
```

### Ollama Model Not Loading

```bash
# Check available models
ollama list

# Re-pull model
ollama pull qwen2.5-coder:7b

# Check memory usage
ollama ps
```

### ADB Device Not Found

```bash
# Kill and restart ADB server
adb kill-server
adb start-server
adb devices

# Check USB connection
# Try different USB port or cable
```

### MobSF API Issues

```bash
# Get MobSF API key (first time)
docker exec -it droidguard-mobsf cat /home/mobsf/.MobSF/secret

# Update .env with the API key
MOBSF_API_KEY=<key_from_above>
```

---

## QUICK START SUMMARY (macOS)

```bash
# 1. Install tools
brew install python@3.11 node@20 jadx apktool semgrep nuclei ollama
brew install --cask docker android-platform-tools

# 2. Install Python tools
pip3 install frida-tools

# 3. Start services
ollama serve &
ollama pull qwen2.5-coder:7b
docker-compose up -d

# 4. Setup Android device
adb devices
# Push and start frida-server (see section 2.5)

# 5. Clone and run
git clone https://github.com/your-org/droidguard-ai.git
cd droidguard-ai
cp .env.example .env
# Edit .env

# 6. Start backend
source venv/bin/activate
uvicorn app.main:app --reload

# 7. Start frontend
cd frontend && npm run dev

# 8. Open http://localhost:3000
```

---

**Installation complete! You're ready to use DroidGuard AI v2.0** 🚀