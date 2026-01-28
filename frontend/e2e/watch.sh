#!/bin/bash

# DroidGuard AI v2.0 - E2E Test Watch Mode
# Opens Playwright UI for interactive test development

set -e

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}DroidGuard AI - Test Watch Mode${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${YELLOW}Opening Playwright UI...${NC}"
echo ""

# Open Playwright UI in watch mode
npx playwright test --ui
