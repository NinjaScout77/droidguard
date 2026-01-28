# DroidGuard AI v2.0 - E2E Test Suite

Comprehensive end-to-end testing suite for DroidGuard AI using Playwright.

## Test Structure

```
e2e/
├── tests/                          # Test suites
│   ├── 01-authentication.spec.ts   # Auth flow tests
│   ├── 02-apk-upload.spec.ts       # APK upload & analysis
│   ├── 03-scan-workflow.spec.ts    # Complete scan lifecycle
│   ├── 04-decision-gate.spec.ts    # Human-in-the-loop approval
│   ├── 05-findings-reports.spec.ts # Findings & report generation
│   └── 06-api-validation.spec.ts   # All API endpoint validation
├── utils/                          # Test utilities
│   ├── api-client.ts              # API client wrapper
│   ├── websocket-client.ts        # WebSocket testing
│   └── pages/                      # Page Object Models
│       ├── login.page.ts
│       ├── dashboard.page.ts
│       └── scan.page.ts
├── fixtures/                       # Test data
├── screenshots/                    # Test screenshots (auto-generated)
├── reports/                        # HTML reports (auto-generated)
├── run-all-tests.sh               # Main test runner
└── watch.sh                        # Interactive test development
```

## Prerequisites

### 1. Services Running
```bash
# Backend (Terminal 1)
cd backend
source ../venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Frontend (Terminal 2)
cd frontend
npm run dev  # Should start on port 3001

# Verify services
curl http://localhost:8000/health  # Should return {"status":"healthy"}
curl http://localhost:3001         # Should return HTML
```

### 2. Test APK
Download test APK to `~/Downloads/sieve.apk`:
- Sieve: https://github.com/mwrlabs/drozer/releases/download/2.3.4/sieve.apk
- Or use any other vulnerable Android app

### 3. Dependencies
```bash
cd frontend
npm install -D @playwright/test axios form-data dotenv ws
npx playwright install chromium
```

## Running Tests

### Quick Start - Run All Tests
```bash
cd frontend/e2e
./run-all-tests.sh
```

This will:
1. Check prerequisites (backend, frontend, APK)
2. Run all 6 test suites
3. Generate HTML report
4. Show summary

### Interactive Test Development
```bash
cd frontend/e2e
./watch.sh
```

Opens Playwright UI for:
- Running tests interactively
- Debugging failures
- Viewing test traces
- Editing tests on the fly

### Run Specific Test Suite
```bash
cd frontend

# Authentication tests
npx playwright test e2e/tests/01-authentication.spec.ts

# APK upload tests
npx playwright test e2e/tests/02-apk-upload.spec.ts

# Full scan workflow
npx playwright test e2e/tests/03-scan-workflow.spec.ts --timeout=360000

# Decision gate tests
npx playwright test e2e/tests/04-decision-gate.spec.ts

# Findings & reports
npx playwright test e2e/tests/05-findings-reports.spec.ts

# API validation
npx playwright test e2e/tests/06-api-validation.spec.ts
```

### Run with Options
```bash
# Debug mode (headed browser, paused)
npx playwright test --debug

# Headed mode (see browser)
npx playwright test --headed

# Generate video for all tests
npx playwright test --video=on

# Slow motion (helpful for debugging)
npx playwright test --headed --slow-mo=1000

# Specific browser
npx playwright test --project=chromium
```

### View Reports
```bash
# After test run
npx playwright show-report

# Opens HTML report at:
# http://localhost:9323
```

## Test Coverage

### Test Suite 1: Authentication (01-authentication.spec.ts)
- ✓ Registration form display and validation
- ✓ Email format validation
- ✓ Password strength validation
- ✓ Successful user registration
- ✓ Duplicate email prevention
- ✓ Login with valid credentials
- ✓ Invalid credential rejection
- ✓ Session persistence after reload
- ✓ Logout functionality
- ✓ Session clearing on logout
- ✓ API authentication
- ✓ Protected endpoint access

### Test Suite 2: APK Upload (02-apk-upload.spec.ts)
- ✓ Upload interface display
- ✓ Drag and drop area
- ✓ File upload via file input
- ✓ Drag and drop upload
- ✓ Non-APK file rejection
- ✓ API-based upload
- ✓ APK list display
- ✓ APK metadata display
- ✓ Permission analysis
- ✓ Exported components display
- ✓ APK deletion

### Test Suite 3: Scan Workflow (03-scan-workflow.spec.ts)
- ✓ Scan creation form
- ✓ Scan creation via UI and API
- ✓ WebSocket connection
- ✓ Real-time scan start messages
- ✓ Phase update notifications
- ✓ Finding discovery notifications
- ✓ Progress tracking in UI
- ✓ All scan phases (Recon, Attack, Exploit, Report)
- ✓ Findings display as discovered
- ✓ Scan pause/resume/cancel
- ✓ Full scan completion
- ✓ Scan list display

### Test Suite 4: Decision Gate (04-decision-gate.spec.ts)
- ✓ Pending decisions notification
- ✓ Decision list display
- ✓ Decision context and details
- ✓ Exploitation details display
- ✓ Risk assessment display
- ✓ Approve decision
- ✓ Reject decision with reason
- ✓ API-based decision submission
- ✓ Bulk decision selection
- ✓ Bulk approve/reject
- ✓ Decision history and status

### Test Suite 5: Findings & Reports (05-findings-reports.spec.ts)
- ✓ Findings table display
- ✓ All column headers
- ✓ Finding rows display
- ✓ Filter by severity
- ✓ Filter by category
- ✓ Filter by OWASP category
- ✓ Search by keyword
- ✓ Finding details page
- ✓ Technical details display
- ✓ Proof of concept display
- ✓ Remediation guidance
- ✓ Export to CSV
- ✓ Export to JSON
- ✓ Report generation (HTML, PDF, Markdown)
- ✓ Report list
- ✓ Report download
- ✓ Report preview

### Test Suite 6: API Validation (06-api-validation.spec.ts)
- ✓ Health endpoint
- ✓ Status endpoint
- ✓ All authentication endpoints
- ✓ All APK endpoints
- ✓ All device endpoints
- ✓ All scan endpoints
- ✓ All findings endpoints
- ✓ All decision endpoints
- ✓ All report endpoints
- ✓ Error handling (401, 404, 400, 422)
- ✓ Request/response validation

**Total: 100+ test cases**

## Expected Test Duration

| Suite | Duration | Notes |
|-------|----------|-------|
| 01-authentication | 1-2 min | Quick auth tests |
| 02-apk-upload | 2-3 min | APK upload and parsing |
| 03-scan-workflow | 5-10 min | Full scan lifecycle |
| 04-decision-gate | 3-5 min | Depends on scan progress |
| 05-findings-reports | 3-5 min | Report generation takes time |
| 06-api-validation | 2-3 min | API endpoint tests |
| **Total** | **15-30 min** | For complete suite |

## Debugging Failed Tests

### 1. View Test Trace
```bash
npx playwright show-trace test-results/<test-name>/trace.zip
```

### 2. View Screenshots
Failed tests automatically capture screenshots:
```
test-results/<test-name>/test-failed-1.png
```

### 3. View Videos
Videos are saved on failure:
```
test-results/<test-name>/video.webm
```

### 4. Run Single Test
```bash
npx playwright test e2e/tests/01-authentication.spec.ts --grep "should login"
```

### 5. Debug Mode
```bash
PWDEBUG=1 npx playwright test e2e/tests/01-authentication.spec.ts
```

## Common Issues

### Backend Not Running
```
Error: connect ECONNREFUSED 127.0.0.1:8000

Solution:
cd backend && source ../venv/bin/activate && uvicorn app.main:app --reload
```

### Frontend Not Running
```
Error: connect ECONNREFUSED 127.0.0.1:3001

Solution:
cd frontend && npm run dev
```

### Test APK Not Found
```
Error: ENOENT: no such file or directory, open '~/Downloads/sieve.apk'

Solution:
Download sieve.apk to ~/Downloads/
```

### WebSocket Timeout
```
Error: WebSocket connection timeout

Solution:
- Check backend WebSocket endpoint at /ws/scan/{id}
- Verify scan is running
- Increase timeout in websocket-client.ts
```

### Test Timeout
```
Error: Test timeout of 120000ms exceeded

Solution:
npx playwright test --timeout=300000
```

## CI/CD Integration

### GitHub Actions
See `.github/workflows/e2e-tests.yml` for full CI setup.

### Docker-based Testing
```bash
# Start all services
docker-compose up -d

# Run tests in container
docker-compose run --rm playwright npx playwright test
```

## Writing New Tests

### 1. Follow Page Object Pattern
```typescript
// utils/pages/mypage.page.ts
import { Page, Locator } from '@playwright/test';

export class MyPage {
  readonly page: Page;
  readonly myButton: Locator;

  constructor(page: Page) {
    this.page = page;
    this.myButton = page.locator('button[data-testid="my-button"]');
  }

  async clickMyButton() {
    await this.myButton.click();
  }
}
```

### 2. Use API Client for Setup
```typescript
test.beforeAll(async () => {
  const apiClient = new APIClient();
  await apiClient.login(email, password);
  const response = await apiClient.uploadAPK(apkPath);
  apkId = response.data.id;
});
```

### 3. Test Naming Convention
```typescript
test.describe('Feature Name', () => {
  test('should do specific thing', async ({ page }) => {
    // Test implementation
  });
});
```

## Best Practices

1. **Independent Tests**: Each test should be self-contained
2. **Setup/Teardown**: Use beforeAll/afterAll for common setup
3. **Wait Strategies**: Use waitForSelector, not arbitrary timeouts
4. **Assertions**: Use Playwright's expect for auto-retry
5. **Selectors**: Prefer data-testid over CSS classes
6. **API Testing**: Combine UI and API validation
7. **WebSocket**: Test real-time updates for scan workflows

## Resources

- [Playwright Documentation](https://playwright.dev/)
- [DroidGuard AI Architecture](../../docs/ARCHITECTURE.md)
- [API Documentation](http://localhost:8000/docs)
- [Testing Guide](../../TESTING_GUIDE.md)

---

**Last Updated**: 2026-01-27
**Test Coverage**: 100+ test cases across 6 suites
