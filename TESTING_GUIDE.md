# DroidGuard AI v2.0 - Testing Guide

## Overview

This guide covers local deployment and functional testing of DroidGuard AI v2.0 using Playwright for end-to-end testing.

## Current Status

✅ **Infrastructure Services Running**:
- PostgreSQL: healthy (port 5432)
- Redis: healthy (port 6379)
- MobSF: running (port 8001)
- Qdrant: running (ports 6333-6334)

✅ **Database**: Migrated and up-to-date
✅ **Python Environment**: Configured with Python 3.12
✅ **Dependencies**: All backend dependencies installed

## Prerequisites

### Required Software
- Docker & Docker Compose (v5.0.1+)
- Python 3.12
- Node.js 18+ (for frontend)
- Git

### Already Configured
The project is already set up with:
- Virtual environment at `/venv` (Python 3.12)
- Frontend dependencies installed
- Infrastructure services running
- Database schema migrated

---

## Quick Start

### 1. Start Backend Server

```bash
# From project root
cd backend
source ../venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

Expected output:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

**Test the backend:**
```bash
curl http://localhost:8000/health
# Expected: {"status":"healthy"}

curl http://localhost:8000/docs
# Expected: API documentation page
```

### 2. Start Frontend Server

```bash
# In a new terminal
cd frontend
npm run dev
```

Expected output:
```
> frontend@1.0.0 dev
> next dev

   ▲ Next.js 14.x
   - Local:        http://localhost:3000
   - Ready in Xms
```

**Test the frontend:**
```bash
curl http://localhost:3000
# Expected: HTML response with Next.js app
```

### 3. Verify Full Stack

Open browser:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/docs
- Backend Health: http://localhost:8000/health

---

## Running Tests

### Backend Unit Tests

```bash
cd backend
source ../venv/bin/activate
pytest -v

# With coverage
pytest --cov=app --cov-report=html

# Specific test file
pytest tests/test_agents.py -v
```

### Frontend E2E Tests (Playwright)

#### Setup (First Time Only)

```bash
cd frontend
npm install -D @playwright/test
npx playwright install
```

#### Run Tests

```bash
# All tests
npx playwright test

# Specific test file
npx playwright test e2e/auth.spec.ts

# With UI
npx playwright test --ui

# Debug mode
npx playwright test --debug

# Generate HTML report
npx playwright show-report
```

#### Available Test Suites

Based on the existing `e2e/` directory:

```bash
# Authentication tests
npx playwright test e2e/auth.spec.ts

# Dashboard tests
npx playwright test e2e/dashboard.spec.ts

# Scan workflow tests
npx playwright test e2e/scan-workflow.spec.ts

# Findings tests
npx playwright test e2e/findings.spec.ts
```

---

## Test Structure

### Backend Tests (`backend/tests/`)

```
backend/tests/
├── conftest.py                 # Pytest fixtures
├── test_agents.py              # Agent functionality
├── test_api.py                 # API endpoints
├── test_auth.py                # Authentication
├── test_decisions.py           # Decision gate
├── test_findings.py            # Findings module
├── test_scan.py                # Scan workflows
└── integration/                # Integration tests
    ├── test_apk_analysis.py
    └── test_full_workflow.py
```

### Frontend Tests (`frontend/e2e/`)

```
frontend/e2e/
├── auth.spec.ts                # Login, registration, logout
├── dashboard.spec.ts           # Dashboard components
├── scan-workflow.spec.ts       # APK upload, scan creation
├── findings.spec.ts            # Findings list, details
├── decisions.spec.ts           # Approval workflow
└── reports.spec.ts             # Report generation
```

---

## Creating New Tests

### Playwright Test Template

```typescript
// frontend/e2e/my-feature.spec.ts
import { test, expect } from '@playwright/test';

test.describe('My Feature', () => {
  test.beforeEach(async ({ page }) => {
    // Login or setup
    await page.goto('/login');
    await page.fill('input[name="email"]', 'test@example.com');
    await page.fill('input[name="password"]', 'password');
    await page.click('button[type="submit"]');
    await page.waitForURL('/dashboard');
  });

  test('should display feature correctly', async ({ page }) => {
    await page.goto('/feature');
    await expect(page.locator('[data-testid="feature-title"]')).toBeVisible();
  });

  test('should handle user interaction', async ({ page }) => {
    await page.goto('/feature');
    await page.click('[data-testid="action-button"]');
    await expect(page.locator('[data-testid="result"]')).toContainText('Success');
  });
});
```

### Backend Test Template

```python
# backend/tests/test_my_feature.py
import pytest
from httpx import AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_feature_endpoint():
    """Test feature endpoint returns correct data."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/feature")
        assert response.status_code == 200
        data = response.json()
        assert "field" in data

@pytest.mark.asyncio
async def test_feature_with_auth(authenticated_client):
    """Test authenticated feature access."""
    response = await authenticated_client.get("/api/feature/protected")
    assert response.status_code == 200
```

---

## Continuous Testing

### Watch Mode (Development)

**Backend:**
```bash
cd backend
source ../venv/bin/activate
ptw -- -v  # pytest-watch
```

**Frontend:**
```bash
cd frontend
npx playwright test --ui
# Opens interactive UI for test development
```

### CI/CD Integration

The project includes GitHub Actions workflow:
- Location: `.github/workflows/e2e-tests.yml`
- Triggers: Push to main/develop, Pull requests
- Runs: Backend + Frontend + E2E tests

**Manual CI run:**
```bash
# From project root
act -W .github/workflows/e2e-tests.yml
```

---

## Test Data Management

### Create Test User

```python
# backend/tests/conftest.py
@pytest.fixture
async def test_user(db_session):
    from app.models.user import User
    user = User(email="test@example.com", hashed_password="...")
    db_session.add(user)
    await db_session.commit()
    return user
```

### Upload Test APK

```bash
# Place test APK in fixtures
cp ~/Downloads/test.apk frontend/e2e/fixtures/test.apk

# Use in tests
const testAPKPath = path.join(__dirname, 'fixtures/test.apk');
await page.setInputFiles('input[type="file"]', testAPKPath);
```

### Seed Database

```bash
cd backend
source ../venv/bin/activate
python scripts/seed_db.py
```

---

## Debugging Tests

### Playwright Debugging

```bash
# Enable debug mode
PWDEBUG=1 npx playwright test

# Headed mode (see browser)
npx playwright test --headed

# Slow motion
npx playwright test --slowmo 1000

# Step through test
npx playwright test --debug
```

### Backend Debugging

```bash
# Enable debug logging
export DEBUG=true
export LOG_LEVEL=DEBUG

# Run with debugger
python -m debugpy --listen 5678 -m pytest tests/test_feature.py

# Or use ipdb
pip install ipdb
# Add: import ipdb; ipdb.set_trace() in test
```

### View Test Traces

```bash
# After test failure
npx playwright show-trace test-results/my-test/trace.zip
```

---

## Performance Testing

### Backend Load Testing

```bash
# Install locust
pip install locust

# Create locustfile
# backend/tests/load/locustfile.py

# Run load test
locust -f tests/load/locustfile.py --host=http://localhost:8000
```

### Frontend Performance

```bash
# Lighthouse CI
npm install -g @lhci/cli
lhci autorun --config=lighthouserc.js
```

---

## Test Coverage

### Backend Coverage

```bash
cd backend
pytest --cov=app --cov-report=html --cov-report=term

# View HTML report
open htmlcov/index.html
```

### Frontend Coverage

```bash
cd frontend
npm run test:coverage

# View report
open coverage/lcov-report/index.html
```

---

## Common Issues & Solutions

### Issue: Backend won't start

```bash
# Check database is running
docker compose ps postgres

# Check .env configuration
cat .env | grep DATABASE_URL

# Verify migrations
cd backend && ../venv/bin/alembic current
```

### Issue: Playwright tests timeout

```bash
# Increase timeout
npx playwright test --timeout 60000

# Or in playwright.config.ts:
timeout: 60000
```

### Issue: Database connection failed

```bash
# Restart PostgreSQL
docker compose restart postgres

# Check connection
psql postgresql://droidguard:droidguard_secret@localhost:5432/droidguard
```

### Issue: Port already in use

```bash
# Find process using port 8000
lsof -i :8000

# Kill process
kill -9 <PID>

# Or use different port
uvicorn app.main:app --port 8001
```

---

## Test Reports

### Generate Comprehensive Report

```bash
#!/bin/bash
# tests/generate_report.sh

echo "Running all tests..."

# Backend tests
cd backend
source ../venv/bin/activate
pytest --cov=app --cov-report=html --cov-report=json --junitxml=test-results/junit.xml

# Frontend tests
cd ../frontend
npx playwright test --reporter=html,json

# Combine reports
# ... custom script to merge results

echo "Reports generated:"
echo "- Backend: backend/htmlcov/index.html"
echo "- Frontend: frontend/playwright-report/index.html"
```

---

## Next Steps

1. **Start Services**: Run backend and frontend servers
2. **Create Test User**: Register via UI or API
3. **Run Health Check**: Verify all services responsive
4. **Execute Test Suite**: Run both backend and frontend tests
5. **Review Results**: Check test reports and coverage

---

## Useful Commands Reference

```bash
# Start all infrastructure
docker compose up -d

# Stop all services
docker compose down

# View logs
docker compose logs -f postgres
docker compose logs -f redis

# Reset database
docker compose down -v
docker compose up -d postgres
cd backend && ../venv/bin/alembic upgrade head

# Clean test cache
find . -type d -name __pycache__ -exec rm -r {} +
find . -type d -name .pytest_cache -exec rm -r {} +
rm -rf frontend/test-results
rm -rf frontend/playwright-report

# Update dependencies
cd backend && pip install -U -r requirements.txt
cd frontend && npm update
```

---

## Resources

- [Playwright Documentation](https://playwright.dev/)
- [Pytest Documentation](https://docs.pytest.org/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [Next.js Testing](https://nextjs.org/docs/testing)

---

**Last Updated**: 2026-01-27
**Status**: Ready for testing
**Test Coverage Target**: >80%
