# Configuration

Complete configuration reference for DroidGuard AI v2.0.

## Table of Contents

- [Environment Variables](#environment-variables)
- [Configuration File](#configuration-file)
- [Application Settings](#application-settings)
- [Database Configuration](#database-configuration)
- [Authentication Settings](#authentication-settings)
- [LLM Configuration](#llm-configuration)
- [MCP Tool Configuration](#mcp-tool-configuration)
- [Rate Limiting](#rate-limiting)
- [Feature Flags](#feature-flags)
- [Storage Settings](#storage-settings)
- [RAG Configuration](#rag-configuration)
- [Security Settings](#security-settings)
- [Production Settings](#production-settings)
- [Environment Examples](#environment-examples)

## Environment Variables

DroidGuard AI uses environment variables for all configuration. Variables are loaded from `.env` file in the backend directory.

### Creating Configuration File

```bash
# Copy example configuration
cp .env.example .env

# Edit with your values
nano .env
```

### Configuration Priority

1. Environment variables (highest priority)
2. `.env` file
3. Default values (lowest priority)

## Configuration File

### Minimal `.env` (Development)

```env
# Required - Database
DATABASE_URL=postgresql+asyncpg://droidguard:password@localhost:5432/droidguard

# Required - Authentication
JWT_SECRET=your-super-secret-key-change-this-to-random-value
```

### Complete `.env` (Production)

```env
# ===================================================================
# APPLICATION
# ===================================================================
APP_NAME=DroidGuard AI
APP_ENV=production
DEBUG=false

# ===================================================================
# DATABASE
# ===================================================================
DATABASE_URL=postgresql+asyncpg://droidguard:secure_password@db.example.com:5432/droidguard

# ===================================================================
# REDIS
# ===================================================================
REDIS_URL=redis://:redis_password@localhost:6379/0

# ===================================================================
# AUTHENTICATION
# ===================================================================
JWT_SECRET=generate_with_openssl_rand_hex_32
JWT_ALGORITHM=HS256
JWT_EXPIRY_HOURS=24

# ===================================================================
# LLM
# ===================================================================
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5-coder:14b
LLM_TIMEOUT=120
LLM_MAX_TOKENS=8192

# ===================================================================
# MOBSF (Optional)
# ===================================================================
MOBSF_URL=http://localhost:8001
MOBSF_API_KEY=your_mobsf_api_key

# ===================================================================
# RATE LIMITING
# ===================================================================
RATE_LIMIT_DEVICE_COMMANDS_PER_MINUTE=60
RATE_LIMIT_API_REQUESTS_PER_MINUTE=100
RATE_LIMIT_LLM_CALLS_PER_MINUTE=20
RATE_LIMIT_EXPLOITATION_PER_FINDING=3

# ===================================================================
# FEATURE FLAGS
# ===================================================================
RAG_ENABLED=true
EXPLOITATION_ENABLED=true
API_TESTING_ENABLED=true
BINARY_ANALYSIS_ENABLED=false

# ===================================================================
# STORAGE
# ===================================================================
APK_STORAGE_PATH=/var/droidguard/apks
REPORT_STORAGE_PATH=/var/droidguard/reports
EVIDENCE_STORAGE_PATH=/var/droidguard/evidence
MAX_UPLOAD_SIZE=524288000

# ===================================================================
# RAG - EMBEDDINGS
# ===================================================================
EMBEDDING_PROVIDER=sentence-transformers
EMBEDDING_MODEL=all-mpnet-base-v2

# ===================================================================
# RAG - QDRANT
# ===================================================================
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION=droidguard_knowledge

# ===================================================================
# RAG - KNOWLEDGE SOURCES
# ===================================================================
HACKERONE_REPORTS_DIR=./data/hackerone_reports
OWASP_KNOWLEDGE_DIR=./data/owasp

# ===================================================================
# DECISION GATE
# ===================================================================
DECISION_GATE_TIMEOUT=3600

# ===================================================================
# AUDIT & LOGGING
# ===================================================================
LOG_LEVEL=INFO
AUDIT_LOGGING_ENABLED=true

# ===================================================================
# DEVELOPMENT
# ===================================================================
AUTO_RELOAD=false
CORS_ORIGINS=https://app.droidguard.ai

# ===================================================================
# PRODUCTION
# ===================================================================
WORKERS=4
SSL_CERTFILE=/etc/ssl/certs/droidguard.crt
SSL_KEYFILE=/etc/ssl/private/droidguard.key

# ===================================================================
# TOOL PATHS (Auto-detected by default)
# ===================================================================
FRIDA_PATH=/usr/local/bin/frida
JADX_PATH=/usr/local/bin/jadx
APKTOOL_PATH=/usr/local/bin/apktool
SEMGREP_PATH=/usr/local/bin/semgrep
NUCLEI_PATH=/usr/local/bin/nuclei
ADB_PATH=/usr/local/bin/adb
GHIDRA_PATH=/opt/ghidra/ghidraRun
```

## Application Settings

### APP_NAME

Application name displayed in logs and reports.

- **Type**: String
- **Default**: `"DroidGuard AI"`
- **Example**: `APP_NAME=DroidGuard AI Pro`

### APP_ENV

Environment identifier.

- **Type**: String
- **Options**: `development`, `staging`, `production`
- **Default**: `"development"`
- **Example**: `APP_ENV=production`

**Effects**:
- `development`: Auto-reload, detailed errors, permissive CORS
- `staging`: Similar to production but with verbose logging
- `production`: Optimized, minimal logging, strict security

### DEBUG

Enable debug mode.

- **Type**: Boolean
- **Default**: `true`
- **Example**: `DEBUG=false`

**Effects**:
- Debug mode shows detailed error traces
- Production should use `DEBUG=false`

---

## Database Configuration

### DATABASE_URL

PostgreSQL database connection string.

- **Type**: String (required)
- **Format**: `postgresql+asyncpg://user:password@host:port/database`
- **Example**: `DATABASE_URL=postgresql+asyncpg://droidguard:password@localhost:5432/droidguard`

**Requirements**:
- PostgreSQL 14+
- Async driver (`asyncpg`)
- Database must exist before first run

**Creating Database**:
```bash
createdb droidguard

# With password
createdb -U postgres droidguard
psql -U postgres droidguard -c "ALTER USER droidguard WITH PASSWORD 'secure_password';"
```

**Connection Pool**:
- Min connections: 5
- Max connections: 20
- Overflow: 10
- Timeout: 30 seconds

**SSL Connections** (Production):
```env
DATABASE_URL=postgresql+asyncpg://droidguard:password@db.example.com:5432/droidguard?ssl=require
```

---

## Redis Configuration

### REDIS_URL

Redis connection string for caching and session management.

- **Type**: String
- **Default**: `"redis://localhost:6379/0"`
- **Format**: `redis://[:password@]host:port/database`
- **Example**: `REDIS_URL=redis://:mypassword@localhost:6379/0`

**Usage**:
- LLM response caching
- Session storage
- Rate limiting
- WebSocket connection tracking

**With Password**:
```env
REDIS_URL=redis://:your_redis_password@localhost:6379/0
```

**Redis Sentinel** (High Availability):
```env
REDIS_URL=redis://sentinel:password@sentinel1:26379,sentinel2:26379,sentinel3:26379/mymaster
```

**Configuration**:
```redis
# /etc/redis/redis.conf
maxmemory 2gb
maxmemory-policy allkeys-lru
requirepass your_redis_password
```

---

## Authentication Settings

### JWT_SECRET

Secret key for JWT token signing.

- **Type**: String (required)
- **Security**: Must be random and secret
- **Example**: `JWT_SECRET=a3f8c9d2e1b4f7a5c8d9e2f1b3c4d5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2`

**Generating Secure Secret**:
```bash
# Using OpenSSL (recommended)
openssl rand -hex 32

# Using Python
python -c "import secrets; print(secrets.token_hex(32))"

# Using Node.js
node -e "console.log(require('crypto').randomBytes(32).toString('hex'))"
```

**Security**:
- NEVER commit JWT_SECRET to version control
- Change secret to invalidate all tokens
- Use different secrets for dev/staging/prod

### JWT_ALGORITHM

Algorithm for JWT signing.

- **Type**: String
- **Default**: `"HS256"`
- **Options**: `HS256`, `HS384`, `HS512`, `RS256`, `RS384`, `RS512`
- **Example**: `JWT_ALGORITHM=HS256`

**Recommended**: `HS256` for symmetric signing (sufficient for most use cases)

### JWT_EXPIRY_HOURS

Token expiration time in hours.

- **Type**: Integer
- **Default**: `24`
- **Range**: 1-168 (1 hour to 7 days)
- **Example**: `JWT_EXPIRY_HOURS=48`

**Recommendations**:
- Development: 24 hours
- Production: 8-12 hours
- High-security: 1-2 hours with refresh tokens

---

## LLM Configuration

### OLLAMA_BASE_URL

Ollama API base URL.

- **Type**: String
- **Default**: `"http://localhost:11434"`
- **Example**: `OLLAMA_BASE_URL=http://192.168.1.100:11434`

**Remote Ollama**:
```env
OLLAMA_BASE_URL=http://llm-server.internal:11434
```

**Verify Connection**:
```bash
curl http://localhost:11434/api/tags
```

### OLLAMA_MODEL

Ollama model to use for LLM operations.

- **Type**: String
- **Default**: `"qwen2.5-coder:7b"`
- **Options**: Any Ollama-compatible model
- **Example**: `OLLAMA_MODEL=qwen2.5-coder:14b`

**Recommended Models**:
| Model | Size | RAM Required | Use Case |
|-------|------|--------------|----------|
| `qwen2.5-coder:7b` | 4.7GB | 8GB | Development, fast |
| `qwen2.5-coder:14b` | 8.9GB | 16GB | Production, accurate |
| `codellama:13b` | 7.4GB | 16GB | Alternative |

**Pulling Models**:
```bash
ollama pull qwen2.5-coder:7b
ollama list  # Verify
```

### LLM_TIMEOUT

Timeout for LLM API calls in seconds.

- **Type**: Integer
- **Default**: `120`
- **Range**: 30-600
- **Example**: `LLM_TIMEOUT=180`

**Recommendations**:
- Fast model (7B): 60-90 seconds
- Large model (14B+): 120-180 seconds
- Complex prompts: 180-300 seconds

### LLM_MAX_TOKENS

Maximum tokens for LLM context window.

- **Type**: Integer
- **Default**: `8192`
- **Range**: 2048-32768 (model-dependent)
- **Example**: `LLM_MAX_TOKENS=16384`

**Model Limits**:
- Qwen2.5-coder: 8192 tokens
- CodeLlama: 16384 tokens
- Custom fine-tuned: Varies

**Optimization**:
- Lower values = faster, less memory
- Higher values = more context, better results

---

## MCP Tool Configuration

### MOBSF_URL

MobSF API base URL (optional).

- **Type**: String
- **Default**: `"http://localhost:8001"`
- **Example**: `MOBSF_URL=http://mobsf.internal:8001`

**Setup**:
```bash
# Docker
docker run -d -p 8001:8000 opensecurity/mobile-security-framework-mobsf

# Get API key
docker exec <container> python manage.py create_api_key
```

### MOBSF_API_KEY

MobSF API authentication key (optional).

- **Type**: String
- **Default**: `None`
- **Example**: `MOBSF_API_KEY=abc123def456...`

**Obtaining Key**:
```bash
# Inside MobSF container
python manage.py create_api_key
```

### Tool Paths

Auto-detected by default. Override if tools are in non-standard locations.

#### FRIDA_PATH

- **Default**: Auto-detected
- **Example**: `FRIDA_PATH=/usr/local/bin/frida`

#### JADX_PATH

- **Default**: Auto-detected
- **Example**: `JADX_PATH=/opt/homebrew/bin/jadx`

#### APKTOOL_PATH

- **Default**: Auto-detected
- **Example**: `APKTOOL_PATH=/usr/local/bin/apktool`

#### SEMGREP_PATH

- **Default**: Auto-detected
- **Example**: `SEMGREP_PATH=/usr/local/bin/semgrep`

#### NUCLEI_PATH

- **Default**: Auto-detected
- **Example**: `NUCLEI_PATH=/usr/local/bin/nuclei`

#### ADB_PATH

- **Default**: Auto-detected
- **Example**: `ADB_PATH=/opt/homebrew/bin/adb`

#### GHIDRA_PATH

- **Default**: `None` (optional)
- **Example**: `GHIDRA_PATH=/opt/ghidra/ghidraRun`

---

## Rate Limiting

### RATE_LIMIT_DEVICE_COMMANDS_PER_MINUTE

Maximum ADB/device commands per minute.

- **Type**: Integer
- **Default**: `60`
- **Example**: `RATE_LIMIT_DEVICE_COMMANDS_PER_MINUTE=120`

**Purpose**: Prevent device overload and connection issues

### RATE_LIMIT_API_REQUESTS_PER_MINUTE

Maximum API requests per minute per user.

- **Type**: Integer
- **Default**: `100`
- **Example**: `RATE_LIMIT_API_REQUESTS_PER_MINUTE=200`

**Purpose**: Prevent API abuse and ensure fair usage

### RATE_LIMIT_LLM_CALLS_PER_MINUTE

Maximum LLM API calls per minute.

- **Type**: Integer
- **Default**: `20`
- **Example**: `RATE_LIMIT_LLM_CALLS_PER_MINUTE=30`

**Purpose**: Manage LLM resource consumption and cost

**Recommendations**:
- Local Ollama: 20-40
- Remote LLM service: 10-20 (cost control)
- GPU-accelerated: 40-60

### RATE_LIMIT_EXPLOITATION_PER_FINDING

Maximum exploitation attempts per finding.

- **Type**: Integer
- **Default**: `3`
- **Example**: `RATE_LIMIT_EXPLOITATION_PER_FINDING=5`

**Purpose**: Prevent repeated failed exploitation attempts

---

## Feature Flags

### RAG_ENABLED

Enable Retrieval Augmented Generation for enhanced knowledge.

- **Type**: Boolean
- **Default**: `false`
- **Example**: `RAG_ENABLED=true`

**Requirements**:
- Qdrant vector database
- Indexed knowledge base
- Embedding model

**When to Enable**:
- Production deployments
- Need for historical context
- Learning from previous scans

**When to Disable**:
- Development/testing
- Resource constraints
- Fresh installations

### EXPLOITATION_ENABLED

Enable exploitation agent and PoC generation.

- **Type**: Boolean
- **Default**: `true`
- **Example**: `EXPLOITATION_ENABLED=false`

**Effects**:
- `true`: Full workflow including exploitation
- `false`: Detection-only mode (no PoCs generated)

**Use Cases for Disabling**:
- Compliance requirements
- Detection-only scans
- CI/CD security gates

### API_TESTING_ENABLED

Enable API endpoint discovery and testing.

- **Type**: Boolean
- **Default**: `true`
- **Example**: `API_TESTING_ENABLED=false`

**Effects**:
- Discover API endpoints from code
- Test API security (auth, injection, etc.)
- Requires network access

### BINARY_ANALYSIS_ENABLED

Enable native binary analysis with Ghidra.

- **Type**: Boolean
- **Default**: `false`
- **Example**: `BINARY_ANALYSIS_ENABLED=true`

**Requirements**:
- Ghidra installed and configured
- Additional ~5-10 minutes per scan
- 4GB+ RAM

**When to Enable**:
- Apps with native libraries
- Advanced security testing
- Reverse engineering focus

---

## Storage Settings

### APK_STORAGE_PATH

Directory for uploaded APK files.

- **Type**: String
- **Default**: `"./storage/apks"`
- **Example**: `APK_STORAGE_PATH=/var/droidguard/apks`

**Recommendations**:
- Use absolute paths in production
- Ensure sufficient disk space (10GB+)
- Regular cleanup of old APKs

### REPORT_STORAGE_PATH

Directory for generated reports.

- **Type**: String
- **Default**: `"./storage/reports"`
- **Example**: `REPORT_STORAGE_PATH=/var/droidguard/reports`

### EVIDENCE_STORAGE_PATH

Directory for exploitation evidence (screenshots, logs, PoCs).

- **Type**: String
- **Default**: `"./storage/evidence"`
- **Example**: `EVIDENCE_STORAGE_PATH=/var/droidguard/evidence`

### MAX_UPLOAD_SIZE

Maximum APK file size in bytes.

- **Type**: Integer
- **Default**: `524288000` (500MB)
- **Example**: `MAX_UPLOAD_SIZE=1048576000` (1GB)

**Recommendations**:
- Development: 200-500MB
- Production: 500MB-1GB
- Enterprise: 1-2GB

**Nginx Configuration** (if using reverse proxy):
```nginx
client_max_body_size 500M;
```

---

## RAG Configuration

### EMBEDDING_PROVIDER

Embedding model provider.

- **Type**: String
- **Default**: `"sentence-transformers"`
- **Options**: `sentence-transformers`, `ollama`
- **Example**: `EMBEDDING_PROVIDER=ollama`

**sentence-transformers**: Local, fast, no API calls
**ollama**: Use Ollama for embeddings

### EMBEDDING_MODEL

Embedding model name.

- **Type**: String
- **Default**: `"all-mpnet-base-v2"`
- **Examples**:
  - Sentence-Transformers: `all-mpnet-base-v2`, `all-MiniLM-L6-v2`
  - Ollama: `nomic-embed-text`, `mxbai-embed-large`

**Model Comparison**:
| Model | Dimensions | Size | Speed | Quality |
|-------|------------|------|-------|---------|
| `all-MiniLM-L6-v2` | 384 | Small | Fast | Good |
| `all-mpnet-base-v2` | 768 | Medium | Medium | Better |
| `nomic-embed-text` | 768 | Large | Slow | Best |

### QDRANT_HOST

Qdrant vector database host.

- **Type**: String
- **Default**: `"localhost"`
- **Example**: `QDRANT_HOST=qdrant.internal`

### QDRANT_PORT

Qdrant port number.

- **Type**: Integer
- **Default**: `6333`
- **Example**: `QDRANT_PORT=6333`

### QDRANT_URL

Complete Qdrant URL.

- **Type**: String
- **Default**: `"http://localhost:6333"`
- **Example**: `QDRANT_URL=http://qdrant.internal:6333`

### QDRANT_COLLECTION

Qdrant collection name.

- **Type**: String
- **Default**: `"droidguard_knowledge"`
- **Example**: `QDRANT_COLLECTION=droidguard_prod`

### Knowledge Source Directories

#### HACKERONE_REPORTS_DIR

Directory containing HackerOne report data.

- **Type**: String
- **Default**: `"./data/hackerone_reports"`
- **Example**: `HACKERONE_REPORTS_DIR=/var/droidguard/data/hackerone`

#### OWASP_KNOWLEDGE_DIR

Directory containing OWASP MASTG/MASVS data.

- **Type**: String
- **Default**: `"./data/owasp"`
- **Example**: `OWASP_KNOWLEDGE_DIR=/var/droidguard/data/owasp`

---

## Security Settings

### DECISION_GATE_TIMEOUT

Timeout for user decisions in seconds.

- **Type**: Integer
- **Default**: `3600` (1 hour)
- **Range**: 300-7200 (5 minutes to 2 hours)
- **Example**: `DECISION_GATE_TIMEOUT=1800`

**Default Behavior**:
- After timeout: All findings marked as "skip"
- User notified via WebSocket event
- Scan continues with no exploitation

**Recommendations**:
- Interactive testing: 1800 (30 minutes)
- Normal testing: 3600 (1 hour)
- Extended review: 7200 (2 hours)

---

## Logging & Audit

### LOG_LEVEL

Application logging level.

- **Type**: String
- **Default**: `"INFO"`
- **Options**: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`
- **Example**: `LOG_LEVEL=WARNING`

**Levels**:
- `DEBUG`: All messages (development only)
- `INFO`: General information (recommended)
- `WARNING`: Warnings and errors
- `ERROR`: Errors only
- `CRITICAL`: Critical errors only

### AUDIT_LOGGING_ENABLED

Enable comprehensive audit logging.

- **Type**: Boolean
- **Default**: `true`
- **Example**: `AUDIT_LOGGING_ENABLED=true`

**Logs**:
- All user actions
- All tool executions
- All exploitation attempts
- All user decisions

**Storage**: Stored in database `audit_log` table

---

## Development Settings

### AUTO_RELOAD

Enable automatic server reload on code changes.

- **Type**: Boolean
- **Default**: `true`
- **Example**: `AUTO_RELOAD=false`

**Usage**:
- Development: `true`
- Production: `false`

### CORS_ORIGINS

Allowed CORS origins (comma-separated).

- **Type**: String
- **Default**: `"http://localhost:3000,http://localhost:5173"`
- **Example**: `CORS_ORIGINS=https://app.droidguard.ai,https://admin.droidguard.ai`

**Production**:
```env
CORS_ORIGINS=https://droidguard.ai
```

---

## Production Settings

### WORKERS

Number of Uvicorn worker processes.

- **Type**: Integer
- **Default**: `4`
- **Recommendation**: `(2 * CPU cores) + 1`
- **Example**: `WORKERS=8`

**Calculation**:
```bash
# 4-core CPU
WORKERS = (2 * 4) + 1 = 9

# 8-core CPU
WORKERS = (2 * 8) + 1 = 17
```

### SSL_CERTFILE

Path to SSL certificate file.

- **Type**: String (optional)
- **Default**: `None`
- **Example**: `SSL_CERTFILE=/etc/ssl/certs/droidguard.crt`

### SSL_KEYFILE

Path to SSL private key file.

- **Type**: String (optional)
- **Default**: `None`
- **Example**: `SSL_KEYFILE=/etc/ssl/private/droidguard.key`

**Generating Self-Signed Certificate** (Development):
```bash
openssl req -x509 -newkey rsa:4096 -nodes \
  -keyout key.pem -out cert.pem -days 365 \
  -subj "/CN=localhost"
```

**Production**: Use Let's Encrypt or commercial certificate

---

## Environment Examples

### Development

```env
APP_ENV=development
DEBUG=true
DATABASE_URL=postgresql+asyncpg://droidguard:dev@localhost:5432/droidguard_dev
JWT_SECRET=dev-secret-key-not-for-production
OLLAMA_MODEL=qwen2.5-coder:7b
RAG_ENABLED=false
BINARY_ANALYSIS_ENABLED=false
AUTO_RELOAD=true
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
LOG_LEVEL=DEBUG
```

### Staging

```env
APP_ENV=staging
DEBUG=false
DATABASE_URL=postgresql+asyncpg://droidguard:staging_password@db-staging:5432/droidguard_staging
JWT_SECRET=staging-secret-key-change-this
OLLAMA_MODEL=qwen2.5-coder:14b
RAG_ENABLED=true
BINARY_ANALYSIS_ENABLED=true
AUTO_RELOAD=false
CORS_ORIGINS=https://staging.droidguard.ai
LOG_LEVEL=INFO
WORKERS=4
```

### Production

```env
APP_ENV=production
DEBUG=false
DATABASE_URL=postgresql+asyncpg://droidguard:prod_secure_password@db-primary:5432/droidguard?ssl=require
REDIS_URL=redis://:redis_prod_password@redis:6379/0
JWT_SECRET=production-secret-key-from-secrets-manager
JWT_EXPIRY_HOURS=8
OLLAMA_BASE_URL=http://llm-cluster:11434
OLLAMA_MODEL=qwen2.5-coder:14b
LLM_TIMEOUT=180
RAG_ENABLED=true
EXPLOITATION_ENABLED=true
API_TESTING_ENABLED=true
BINARY_ANALYSIS_ENABLED=true
APK_STORAGE_PATH=/var/droidguard/apks
REPORT_STORAGE_PATH=/var/droidguard/reports
EVIDENCE_STORAGE_PATH=/var/droidguard/evidence
MAX_UPLOAD_SIZE=1048576000
QDRANT_URL=http://qdrant-cluster:6333
DECISION_GATE_TIMEOUT=3600
LOG_LEVEL=WARNING
AUDIT_LOGGING_ENABLED=true
AUTO_RELOAD=false
CORS_ORIGINS=https://app.droidguard.ai
WORKERS=16
SSL_CERTFILE=/etc/ssl/certs/droidguard.crt
SSL_KEYFILE=/etc/ssl/private/droidguard.key
```

---

**Complete**: All documentation files created successfully!

Return to: [README](README.md) - Documentation index
