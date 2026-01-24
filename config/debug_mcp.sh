#!/bin/bash
# Debug MCP Server Entry Points

echo "=============================================="
echo "Checking MCP Server Entry Points"
echo "=============================================="

SKILLS_DIR="/Users/pradeepsuvarna/.claude/skills"

echo ""
echo "1. apktool-mcp-server:"
echo "   Directory contents:"
ls -la "$SKILLS_DIR/apktool-mcp-server/" 2>/dev/null | head -10
echo ""
echo "   Looking for entry point..."
find "$SKILLS_DIR/apktool-mcp-server" -name "*.py" -type f 2>/dev/null | head -5
echo ""
echo "   Checking venv:"
ls -la "$SKILLS_DIR/apktool-mcp-server/venv/bin/" 2>/dev/null | grep python

echo ""
echo "=============================================="
echo "2. lauriewired-ghidramcp:"
echo "   Directory contents:"
ls -la "$SKILLS_DIR/lauriewired-ghidramcp/" 2>/dev/null | head -10
echo ""
echo "   Looking for entry point..."
find "$SKILLS_DIR/lauriewired-ghidramcp" -name "*.py" -type f 2>/dev/null | head -5
echo ""
echo "   Checking if it's a module:"
ls -la "$SKILLS_DIR/lauriewired-ghidramcp/ghidra_mcp/" 2>/dev/null | head -5
echo ""
echo "   Checking venv:"
ls -la "$SKILLS_DIR/lauriewired-ghidramcp/venv/bin/" 2>/dev/null | grep python

echo ""
echo "=============================================="
echo "3. ghidramcp (original):"
echo "   Directory contents:"
ls -la "$SKILLS_DIR/ghidramcp/" 2>/dev/null | head -10
echo ""
echo "   Looking for entry point..."
find "$SKILLS_DIR/ghidramcp" -name "*.py" -type f 2>/dev/null | head -5

echo ""
echo "=============================================="
echo "Testing MCP Server Commands"
echo "=============================================="

echo ""
echo "Testing apktool-mcp-server..."
timeout 3 "$SKILLS_DIR/apktool-mcp-server/venv/bin/python" "$SKILLS_DIR/apktool-mcp-server/main.py" --help 2>&1 || echo "No --help, trying direct run..."

echo ""
echo "Testing ghidra_mcp module..."
timeout 3 "$SKILLS_DIR/lauriewired-ghidramcp/venv/bin/python" -m ghidra_mcp --help 2>&1 || echo "Module test complete"

echo ""
echo "=============================================="
echo "Done!"
echo "=============================================="
