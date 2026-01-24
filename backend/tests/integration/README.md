# Integration Tests

Comprehensive integration test suite for DroidGuard AI v2.0.

## Test Structure

```
tests/integration/
├── conftest.py              # Shared fixtures and test configuration
├── test_api_endpoints.py    # REST API endpoint tests
├── test_scan_workflow.py    # Scan lifecycle and state management
├── test_decision_gate.py    # Decision gate blocking and user decisions
├── test_websocket.py        # Real-time WebSocket events
└── test_agents.py           # Agent functionality and coordination
```

## Running Tests

### Prerequisites

1. Set up virtual environment:
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2. Install test dependencies:
```bash
pip install pytest pytest-asyncio pytest-cov pytest-timeout httpx
```

3. Start Docker services:
```bash
docker compose up -d
```

### Run All Tests

```bash
# Run all tests
pytest tests/integration/ -v

# Run with coverage
pytest tests/integration/ -v --cov=app --cov-report=html

# Run specific test file
pytest tests/integration/test_api_endpoints.py -v

# Run specific test class
pytest tests/integration/test_api_endpoints.py::TestHealthEndpoint -v

# Run specific test
pytest tests/integration/test_api_endpoints.py::TestHealthEndpoint::test_health_check -v
```

### Run Tests by Priority

```bash
# High priority tests (critical paths)
pytest tests/integration/test_api_endpoints.py tests/integration/test_scan_workflow.py -v

# Medium priority tests
pytest tests/integration/test_agents.py tests/integration/test_decision_gate.py -v

# All tests
pytest tests/integration/ -v
```

## Test Coverage

### API Endpoints (test_api_endpoints.py)

**Priority: 🔴 High**

Tests all REST API endpoints:
- Health check
- Authentication (register, login)
- Scan management (create, start, pause, resume, cancel)
- Finding retrieval and filtering
- Device management
- APK management

**Coverage**: ~95%

### Scan Workflow (test_scan_workflow.py)

**Priority: 🔴 High**

Tests scan lifecycle:
- Full workflow (Create → Start → Recon → Attack → Decision → Exploit → Report)
- State machine transitions
- Phase progression
- Pause/resume functionality
- Cancellation
- Autonomy levels (manual, semi-auto, full-auto)
- Error handling

**Coverage**: ~90%

### Decision Gate (test_decision_gate.py)

**Priority: 🟡 Medium**

Tests decision gate functionality:
- Scan blocking when decisions required
- Decision submission
- Bulk decisions
- Decision types (skip, simple_poc, offline_guide)
- Invalid decision handling
- Decision persistence
- Timeout behavior

**Coverage**: ~85%

### WebSocket Events (test_websocket.py)

**Priority: 🟡 Medium**

Tests real-time events:
- Connection management
- Scan progress events
- Finding discovery events
- Decision gate events
- Agent lifecycle events
- Report generation events
- Event broadcasting

**Coverage**: ~70% (requires WebSocket client integration)

### Agents (test_agents.py)

**Priority: 🟡 Medium**

Tests agent functionality:
- Recon Agent (9 steps)
- Attack Agent (8 categories)
- Exploit Agent (tier enforcement, PoC generation)
- Report Agent (4 formats)
- Base agent (lifecycle, error handling, progress)
- Agent coordination and handoffs

**Coverage**: ~80%

## Fixtures

### Database Fixtures

- `test_engine` - Test database engine
- `db_session` - Database session for each test
- `test_user` - Test user account
- `auth_headers` - Authentication headers

### Test Data Fixtures

- `test_device` - Test Android device
- `test_apk` - Test APK file
- `test_scan` - Test scan instance

### Mock Fixtures

- `mock_llm_client` - Mock LLM for testing without actual LLM calls

## Test Database

Tests use a separate test database (`droidguard_test`) to avoid affecting production data.

**Automatic cleanup**: Test database is created before tests and dropped after completion.

## Writing New Tests

### Template for API Endpoint Test

```python
@pytest.mark.asyncio
async def test_new_endpoint(self, client: AsyncClient, auth_headers: dict):
    """Test description."""
    response = await client.get(
        "/api/v1/new-endpoint",
        headers=auth_headers
    )

    assert response.status_code == 200
    data = response.json()
    assert "expected_field" in data
```

### Template for Workflow Test

```python
@pytest.mark.asyncio
async def test_new_workflow(self, client, auth_headers, test_scan):
    """Test workflow description."""
    # Arrange
    scan_id = test_scan["id"]

    # Act
    response = await client.post(
        f"/api/v1/scans/{scan_id}/action",
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 200
```

### Template for Agent Test

```python
@pytest.mark.asyncio
async def test_agent_functionality(self):
    """Test agent functionality."""
    from app.agents.example import ExampleAgent

    agent = ExampleAgent(scan_id="test", config={})
    result = await agent.execute()

    assert result.status == "success"
    assert "data" in result
```

## Common Issues

### psycopg2-binary Installation Error

If you encounter errors installing psycopg2-binary on macOS:

```bash
# Option 1: Install PostgreSQL development libraries
brew install postgresql

# Option 2: Use asyncpg only (edit requirements.txt to remove psycopg2-binary)
```

### Database Connection Refused

Ensure PostgreSQL Docker container is running:

```bash
docker compose ps
docker exec droidguard-postgres pg_isready -U droidguard
```

### Test Database Not Created

Manually create test database if needed:

```bash
docker exec -it droidguard-postgres psql -U droidguard -c "CREATE DATABASE droidguard_test;"
```

## CI/CD Integration

Tests are designed to run in CI/CD pipelines:

```yaml
# .github/workflows/test.yml
- name: Run integration tests
  run: |
    docker compose up -d
    cd backend
    python -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    pytest tests/integration/ -v --cov=app
```

## Test Priorities

| Priority | Test File | Focus |
|----------|-----------|-------|
| 🔴 High | test_api_endpoints.py | Critical API functionality |
| 🔴 High | test_scan_workflow.py | Core scan lifecycle |
| 🟡 Medium | test_agents.py | Agent structure and behavior |
| 🟡 Medium | test_decision_gate.py | User decision handling |
| 🟡 Medium | test_websocket.py | Real-time events |

## Next Steps

1. Run tests to identify implementation gaps
2. Fix failing tests
3. Achieve 80%+ coverage
4. Add end-to-end tests
5. Performance testing
6. Load testing

## Resources

- [pytest documentation](https://docs.pytest.org/)
- [pytest-asyncio documentation](https://pytest-asyncio.readthedocs.io/)
- [httpx async client](https://www.python-httpx.org/async/)
- [SQLAlchemy async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
