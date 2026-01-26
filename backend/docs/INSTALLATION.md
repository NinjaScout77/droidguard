# Installation Guide

Complete setup guide for DroidGuard AI v2.0 on macOS, Linux, and Windows.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Quick Install (Development)](#quick-install-development)
- [Production Install](#production-install)
- [Component Setup](#component-setup)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **CPU** | 4 cores | 8+ cores |
| **RAM** | 8 GB | 16+ GB |
| **Storage** | 20 GB | 50+ GB SSD |
| **OS** | macOS 12+, Ubuntu 20.04+, Windows 10+ | macOS 14+, Ubuntu 22.04+ |

### Required Software

```bash
# Check Python version
python --version  # Must be 3.11+

# Check Node.js version (for frontend)
node --version  # Must be 20+

# Check Docker version
docker --version  # Must be 24+

# Check PostgreSQL
psql --version  # Must be 14+

# Check Redis
redis-cli --version  # Must be 6+
```

## Quick Install (Development)

### 1. Install System Dependencies

#### macOS (Homebrew)
```bash
# Install Homebrew if not installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install dependencies
brew install python@3.11 postgresql@14 redis node@20
brew install adb frida-tools jadx apktool semgrep nuclei

# Install Ollama
brew install ollama

# Start services
brew services start postgresql@14
brew services start redis
ollama serve &
```

#### Ubuntu/Debian
```bash
# Update package list
sudo apt update

# Install Python 3.11
sudo add-apt-repository ppa:deadsnakes/ppa
sudo apt install python3.11 python3.11-venv python3.11-dev

# Install PostgreSQL and Redis
sudo apt install postgresql-14 redis-server

# Install Node.js 20
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install nodejs

# Install Android SDK
sudo apt install android-sdk-platform-tools

# Install Ollama
curl https://ollama.ai/install.sh | sh

# Start services
sudo systemctl start postgresql
sudo systemctl start redis-server
sudo systemctl start ollama
```

#### Windows (via WSL2)
```bash
# Install WSL2 first
wsl --install -d Ubuntu-22.04

# Then follow Ubuntu instructions above
```

### 2. Install Security Tools

```bash
# Frida
pip install frida-tools

# JADX
# macOS
brew install jadx

# Linux
wget https://github.com/skylot/jadx/releases/latest/download/jadx-1.4.7.zip
unzip jadx-1.4.7.zip -d ~/jadx
export PATH=$PATH:~/jadx/bin

# APKTool
# macOS
brew install apktool

# Linux
wget https://raw.githubusercontent.com/iBotPeaches/Apktool/master/scripts/linux/apktool
wget https://bitbucket.org/iBotPeaches/apktool/downloads/apktool_2.9.0.jar
mv apktool_2.9.0.jar apktool.jar
chmod +x apktool apktool.jar
sudo mv apktool apktool.jar /usr/local/bin/

# Semgrep
pip install semgrep

# Nuclei
# macOS
brew install nuclei

# Linux
go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest
```

### 3. Clone Repository

```bash
git clone https://github.com/droidguard-ai/droidguard-v2.git
cd droidguard-v2
```

### 4. Setup Backend

```bash
cd backend

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Edit .env with your configuration
nano .env
```

#### Minimal `.env` Configuration

```env
# Application
APP_NAME=DroidGuard AI
APP_ENV=development
DEBUG=true

# Database
DATABASE_URL=postgresql+asyncpg://droidguard:your_password@localhost:5432/droidguard

# Redis
REDIS_URL=redis://localhost:6379/0

# Authentication
JWT_SECRET=your-super-secret-key-change-this
JWT_ALGORITHM=HS256
JWT_EXPIRY_HOURS=24

# LLM
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5-coder:7b
LLM_TIMEOUT=120

# Storage
APK_STORAGE_PATH=./storage/apks
REPORT_STORAGE_PATH=./storage/reports
EVIDENCE_STORAGE_PATH=./storage/evidence

# Feature Flags
RAG_ENABLED=false
EXPLOITATION_ENABLED=true
API_TESTING_ENABLED=true

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
```

### 5. Setup Database

```bash
# Create database
createdb droidguard

# Run migrations
alembic upgrade head

# Verify
psql droidguard -c "\dt"
```

### 6. Download LLM Model

```bash
# Pull Ollama model (7B recommended for dev)
ollama pull qwen2.5-coder:7b

# For better results (requires 16GB+ RAM)
ollama pull qwen2.5-coder:14b

# Verify
ollama list
```

### 7. Start Backend

```bash
# Development mode (auto-reload)
uvicorn app.main:app --reload --port 8000

# Or using make
make dev
```

Backend will be available at:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

### 8. Setup Frontend (Optional)

```bash
cd ../frontend

# Install dependencies
npm install

# Create .env
cp .env.example .env

# Start development server
npm run dev
```

Frontend will be available at: http://localhost:5173

### 9. Setup CLI (Optional)

```bash
cd ../cli

# Install in development mode
pip install -e .

# Configure
droidguard config --api-url http://localhost:8000

# Verify
droidguard --version
```

## Production Install

### Using Docker Compose

```bash
# Clone repository
git clone https://github.com/droidguard-ai/droidguard-v2.git
cd droidguard-v2

# Create production .env
cp .env.example .env
# Edit with production values

# Build and start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
```

Services:
- Backend: http://localhost:8000
- Frontend: http://localhost:3000
- PostgreSQL: localhost:5432
- Redis: localhost:6379
- Qdrant: localhost:6333

### Manual Production Setup

#### 1. Setup PostgreSQL (Production)

```bash
# Install
sudo apt install postgresql-14

# Create user and database
sudo -u postgres psql
CREATE USER droidguard WITH PASSWORD 'strong_password';
CREATE DATABASE droidguard OWNER droidguard;
GRANT ALL PRIVILEGES ON DATABASE droidguard TO droidguard;
\q

# Configure connection pooling (optional)
sudo apt install pgbouncer
```

#### 2. Setup Redis (Production)

```bash
# Install
sudo apt install redis-server

# Configure for production
sudo nano /etc/redis/redis.conf
# Set: maxmemory 2gb
# Set: maxmemory-policy allkeys-lru
# Set: requirepass your_redis_password

# Restart
sudo systemctl restart redis-server
```

#### 3. Setup Nginx (Reverse Proxy)

```nginx
# /etc/nginx/sites-available/droidguard
server {
    listen 80;
    server_name droidguard.yourdomain.com;

    client_max_body_size 500M;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/droidguard /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# Setup SSL with Let's Encrypt
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d droidguard.yourdomain.com
```

#### 4. Setup Systemd Service

```ini
# /etc/systemd/system/droidguard.service
[Unit]
Description=DroidGuard AI Backend
After=network.target postgresql.service redis.service

[Service]
Type=notify
User=droidguard
WorkingDirectory=/opt/droidguard/backend
Environment="PATH=/opt/droidguard/backend/venv/bin"
ExecStart=/opt/droidguard/backend/venv/bin/gunicorn app.main:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000 \
    --timeout 300 \
    --access-logfile /var/log/droidguard/access.log \
    --error-logfile /var/log/droidguard/error.log
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Start service
sudo systemctl daemon-reload
sudo systemctl enable droidguard
sudo systemctl start droidguard
sudo systemctl status droidguard
```

## Component Setup

### MobSF (Optional, for advanced static analysis)

```bash
# Using Docker
docker pull opensecurity/mobile-security-framework-mobsf
docker run -d -p 8001:8000 opensecurity/mobile-security-framework-mobsf

# Get API key
docker exec -it <container_id> python manage.py create_api_key

# Add to .env
MOBSF_URL=http://localhost:8001
MOBSF_API_KEY=your_api_key
```

### RAG Setup (Optional, for enhanced knowledge)

```bash
# Install Qdrant
docker run -d -p 6333:6333 qdrant/qdrant

# Enable in .env
RAG_ENABLED=true
QDRANT_URL=http://localhost:6333

# Download embeddings model
pip install sentence-transformers
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-mpnet-base-v2')"

# Index knowledge base
python -m app.rag.indexer --source data/owasp --source data/hackerone
```

### Android Device Setup

#### Physical Device
```bash
# Enable USB debugging on device
# Settings → About → Tap Build Number 7 times
# Settings → Developer Options → Enable USB Debugging

# Connect device
adb devices

# Verify
adb shell getprop ro.build.version.sdk
```

#### Emulator
```bash
# Install Android Studio
# Create AVD (API 30+, Google APIs, x86_64)

# Start emulator
emulator -avd Pixel_6_API_33 -no-snapshot-load

# Verify
adb devices
```

## Verification

### 1. Health Check

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "database": "connected",
  "redis": "connected",
  "mcp_tools": {
    "frida": "available",
    "apktool": "available",
    "jadx": "available"
  }
}
```

### 2. Create Test User

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePassword123!",
    "name": "Test User"
  }'
```

### 3. Upload Test APK

```bash
# Login first
TOKEN=$(curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"SecurePassword123!"}' \
  | jq -r '.access_token')

# Upload APK
curl -X POST http://localhost:8000/api/v1/apks \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@test.apk"
```

## Troubleshooting

### Database Connection Failed

```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Check connection
psql -U droidguard -d droidguard -h localhost

# Reset password
sudo -u postgres psql
ALTER USER droidguard WITH PASSWORD 'new_password';
\q
```

### Redis Connection Failed

```bash
# Check Redis is running
redis-cli ping  # Should return PONG

# Check password
redis-cli -a your_password ping
```

### Ollama Model Not Found

```bash
# List models
ollama list

# Pull model
ollama pull qwen2.5-coder:7b

# Test model
ollama run qwen2.5-coder:7b "Hello"
```

### Frida Not Working

```bash
# Reinstall frida-tools
pip uninstall frida-tools frida
pip install frida-tools

# Check device connection
frida-ps -U

# Start frida-server on device
adb push frida-server /data/local/tmp/
adb shell chmod 755 /data/local/tmp/frida-server
adb shell /data/local/tmp/frida-server &
```

### Permission Errors

```bash
# Create storage directories
mkdir -p storage/apks storage/reports storage/evidence
chmod 755 storage storage/apks storage/reports storage/evidence
```

### Port Already in Use

```bash
# Find process using port 8000
lsof -ti:8000
# Or
netstat -tlnp | grep 8000

# Kill process
kill -9 <PID>
```

## Next Steps

- [Configuration Guide](CONFIGURATION.md) - Customize your installation
- [Quick Start Tutorial](tutorials/QUICKSTART.md) - Run your first scan
- [API Reference](API.md) - Integrate with your tools

---

Need help? Check [Troubleshooting](ops/TROUBLESHOOTING.md) or open an issue on GitHub.
