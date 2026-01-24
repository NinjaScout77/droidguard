# DroidGuard AI v2.0 - Backend

FastAPI backend for the DroidGuard AI security testing platform.

## Quick Start

### 1. Start Docker Services

```bash
# From project root
docker-compose up -d postgres redis mobsf
```

### 2. Install Dependencies

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run Database Migrations

```bash
# Create initial migration (first time only)
alembic revision --autogenerate -m "Initial schema"

# Apply migrations
alembic upgrade head
```

### 4. Start Development Server

```bash
# From backend directory
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc

## API Endpoints

### Authentication
- `POST /api/v1/auth/register` - Register new user
- `POST /api/v1/auth/login` - Login and get JWT token

### Devices
- `POST /api/v1/devices/` - Register device
- `GET /api/v1/devices/` - List devices
- `GET /api/v1/devices/{id}` - Get device
- `PATCH /api/v1/devices/{id}` - Update device
- `DELETE /api/v1/devices/{id}` - Delete device

### APKs
- `POST /api/v1/apks/upload` - Upload APK
- `GET /api/v1/apks/` - List APKs
- `GET /api/v1/apks/{id}` - Get APK
- `DELETE /api/v1/apks/{id}` - Delete APK

### Scans
- `POST /api/v1/scans/` - Create scan
- `GET /api/v1/scans/` - List scans
- `GET /api/v1/scans/{id}` - Get scan
- `PATCH /api/v1/scans/{id}` - Update scan
- `GET /api/v1/scans/{id}/findings` - Get findings

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_health.py -v
```

## Development

### Code Quality

```bash
# Format code
black app tests

# Lint code
ruff check app tests

# Type checking
mypy app
```

### Database

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1

# View migration history
alembic history
```

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── core/                # Core modules
│   │   ├── config.py        # Settings
│   │   ├── database.py      # Database setup
│   │   └── security.py      # Auth utilities
│   ├── models/              # SQLAlchemy models
│   ├── schemas/             # Pydantic schemas
│   ├── api/                 # API routes
│   ├── agents/              # Agent implementations (Phase 3+)
│   ├── mcp/                 # MCP adapters (Phase 2)
│   ├── orchestrator/        # Mission control (Phase 8)
│   └── llm/                 # LLM integration (Phase 3+)
├── tests/                   # Test suite
├── alembic/                 # Database migrations
└── requirements.txt         # Python dependencies
```

## Environment Variables

See `.env` file. Key variables:

- `DATABASE_URL` - PostgreSQL connection string
- `JWT_SECRET` - Secret for JWT tokens (auto-generated)
- `OLLAMA_BASE_URL` - Ollama LLM endpoint
- `MOBSF_URL` - MobSF static analysis endpoint

## Phase Status

✅ **Phase 1 Complete** - Foundation (DB, Auth, API)
✅ **Phase 2 Complete** - MCP Integration + RAG
✅ **Phase 3 Complete** - Recon Agent + LLM + Memory
✅ **Phase 4 Complete** - Attack Agent + Vulnerability Detection

### Phase 4 Highlights
- 🎯 **Attack Agent**: Vulnerability detection with 56 predefined tests
- 🔍 **8 Test Categories**: STORAGE, PLATFORM, NETWORK, CRYPTO, AUTH, CODE, RESILIENCE, API
- 🧠 **Dynamic Test Generation**: LLM generates context-aware follow-up tests
- 📊 **Exploitability Assessment**: Automated tier classification (0-4)
- 🏗️ **Build-Aware Testing**: Different test sets for dev/staging/production
- 🔄 **Finding Deduplication**: Prevents duplicate vulnerability reports
- 📝 **Attack Prompts**: Dynamic tests + exploitability assessment

Next: **Phase 5** - User Decision Gate (CRITICAL)
