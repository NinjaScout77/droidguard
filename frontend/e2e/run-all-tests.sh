#!/bin/bash

# DroidGuard AI v2.0 - E2E Test Runner
# Runs all comprehensive test suites and generates HTML report

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}DroidGuard AI v2.0 - E2E Test Suite${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Check prerequisites
echo -e "${YELLOW}Checking prerequisites...${NC}"

# Check if backend is running
if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${RED}✗ Backend not running on port 8000${NC}"
    echo "  Please start backend: cd backend && uvicorn app.main:app --reload"
    exit 1
fi
echo -e "${GREEN}✓ Backend is running${NC}"

# Check if frontend is running
if ! curl -s http://localhost:3001 > /dev/null 2>&1; then
    echo -e "${RED}✗ Frontend not running on port 3001${NC}"
    echo "  Please start frontend: cd frontend && npm run dev"
    exit 1
fi
echo -e "${GREEN}✓ Frontend is running${NC}"

# Check if test APK exists
if [ ! -f "$HOME/Downloads/sieve.apk" ]; then
    echo -e "${RED}✗ Test APK not found at ~/Downloads/sieve.apk${NC}"
    echo "  Please download sieve.apk to ~/Downloads/"
    exit 1
fi
echo -e "${GREEN}✓ Test APK found${NC}"

# Check if Playwright is installed
if ! npx playwright --version > /dev/null 2>&1; then
    echo -e "${RED}✗ Playwright not installed${NC}"
    echo "  Installing Playwright..."
    npm install -D @playwright/test
    npx playwright install chromium
fi
echo -e "${GREEN}✓ Playwright is installed${NC}"

echo ""
echo -e "${YELLOW}Running E2E tests...${NC}"
echo ""

# Run tests
npx playwright test \
  --reporter=html,json,list \
  --output=test-results \
  --headed=false

# Check test result
if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}✓ All tests passed!${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo -e "${YELLOW}View HTML report:${NC}"
    echo "  npx playwright show-report"
    echo ""
else
    echo ""
    echo -e "${RED}========================================${NC}"
    echo -e "${RED}✗ Some tests failed${NC}"
    echo -e "${RED}========================================${NC}"
    echo ""
    echo -e "${YELLOW}View HTML report for details:${NC}"
    echo "  npx playwright show-report"
    echo ""
    exit 1
fi
