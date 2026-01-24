#!/bin/bash
# Debug failing MCP servers

echo "=============================================="
echo "Testing Failing MCP Servers"
echo "=============================================="

# Test android-mcp-server
echo ""
echo "1. Testing android-mcp-server..."
echo "   Command: python server.py"
cd /Users/pradeepsuvarna/.claude/skills/android-mcp-server
./venv/bin/python server.py 2>&1 &
PID=$!
sleep 2
kill $PID 2>/dev/null
echo "   Exit code: $?"

# Check if it needs different entry
echo "   Checking for alternative entry points..."
ls -la *.py 2>/dev/null
cat pyproject.toml 2>/dev/null | grep -A10 "\[project.scripts\]"
cat pyproject.toml 2>/dev/null | grep -A10 "entry"

# Test mobsf-mcp-server
echo ""
echo "2. Testing mobsf-mcp-server..."
echo "   Command: node index.js"
cd /Users/pradeepsuvarna/.claude/skills/mobsf-mcp-server
node index.js 2>&1 &
PID=$!
sleep 2
kill $PID 2>/dev/null
echo "   Exit code: $?"

# Check package.json
echo "   Checking package.json..."
cat package.json | grep -E '"main"|"bin"|"scripts"' | head -5

# Test mobile-mcp
echo ""
echo "3. Testing mobile-mcp..."
echo "   Command: node lib/index.js"
cd /Users/pradeepsuvarna/.claude/skills/mobile-mcp
ls -la lib/ 2>/dev/null | head -5
node lib/index.js 2>&1 &
PID=$!
sleep 2
kill $PID 2>/dev/null
echo "   Exit code: $?"

# Try alternative
echo "   Trying: node index.js"
node index.js 2>&1 &
PID=$!
sleep 2
kill $PID 2>/dev/null
echo "   Exit code: $?"

# Test phone-mcp
echo ""
echo "4. Testing phone-mcp..."
echo "   Command: python -m phone_mcp"
cd /Users/pradeepsuvarna/.claude/skills/phone-mcp
./venv/bin/python -m phone_mcp 2>&1 &
PID=$!
sleep 2
kill $PID 2>/dev/null
echo "   Exit code: $?"

# Check structure
echo "   Checking module structure..."
ls -la phone_mcp/ 2>/dev/null | head -5
ls -la *.py 2>/dev/null

echo ""
echo "=============================================="
echo "Checking for MCP/FastMCP patterns..."
echo "=============================================="

# Check if servers use mcp or fastmcp
echo ""
echo "android-mcp-server imports:"
head -30 /Users/pradeepsuvarna/.claude/skills/android-mcp-server/server.py | grep -E "^import|^from"

echo ""
echo "mobsf-mcp-server structure:"
head -30 /Users/pradeepsuvarna/.claude/skills/mobsf-mcp-server/index.js | head -20

echo ""
echo "mobile-mcp structure:"
ls /Users/pradeepsuvarna/.claude/skills/mobile-mcp/
cat /Users/pradeepsuvarna/.claude/skills/mobile-mcp/package.json | head -20

echo ""
echo "phone-mcp structure:"
ls /Users/pradeepsuvarna/.claude/skills/phone-mcp/
ls /Users/pradeepsuvarna/.claude/skills/phone-mcp/phone_mcp/ 2>/dev/null

echo ""
echo "=============================================="
echo "Done!"
echo "=============================================="
