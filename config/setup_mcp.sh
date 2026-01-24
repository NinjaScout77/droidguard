#!/bin/bash
# DroidGuard AI v2.0 - MCP Configuration Setup Script
# Run this script to configure Claude Desktop/Code with your MCP servers

set -e

CLAUDE_CONFIG_DIR="$HOME/Library/Application Support/Claude"
CLAUDE_CONFIG_FILE="$CLAUDE_CONFIG_DIR/claude_desktop_config.json"
BACKUP_FILE="$CLAUDE_CONFIG_DIR/claude_desktop_config.backup.json"

echo "=============================================="
echo "DroidGuard AI v2.0 - MCP Configuration Setup"
echo "=============================================="
echo ""

# Check if config directory exists
if [ ! -d "$CLAUDE_CONFIG_DIR" ]; then
    echo "Creating Claude config directory..."
    mkdir -p "$CLAUDE_CONFIG_DIR"
fi

# Backup existing config
if [ -f "$CLAUDE_CONFIG_FILE" ]; then
    echo "Backing up existing config to: $BACKUP_FILE"
    cp "$CLAUDE_CONFIG_FILE" "$BACKUP_FILE"
fi

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Check if our config file exists
if [ -f "$SCRIPT_DIR/claude_desktop_config.json" ]; then
    echo "Installing MCP configuration..."
    cp "$SCRIPT_DIR/claude_desktop_config.json" "$CLAUDE_CONFIG_FILE"
    echo "✅ Configuration installed successfully!"
else
    echo "❌ Error: claude_desktop_config.json not found in $SCRIPT_DIR"
    exit 1
fi

echo ""
echo "=============================================="
echo "Verifying MCP Server Paths..."
echo "=============================================="

# Check each MCP server path
SKILLS_DIR="$HOME/.claude/skills"

check_mcp() {
    local name=$1
    local path=$2
    if [ -d "$path" ]; then
        echo "✅ $name: $path"
    else
        echo "❌ $name: NOT FOUND at $path"
    fi
}

check_mcp "android-mcp-server" "$SKILLS_DIR/android-mcp-server"
check_mcp "mobsf-mcp-server" "$SKILLS_DIR/mobsf-mcp-server"
check_mcp "apktool-mcp-server" "$SKILLS_DIR/apktool-mcp-server"
check_mcp "ghidramcp" "$SKILLS_DIR/ghidramcp"
check_mcp "lauriewired-ghidramcp" "$SKILLS_DIR/lauriewired-ghidramcp"
check_mcp "APK-Security-Guard-MCP-Suite" "$SKILLS_DIR/APK-Security-Guard-MCP-Suite"
check_mcp "mobile-mcp" "$SKILLS_DIR/mobile-mcp"
check_mcp "phone-mcp" "$SKILLS_DIR/phone-mcp"
check_mcp "phonepi-mcp" "$SKILLS_DIR/phonepi-mcp"

echo ""
echo "=============================================="
echo "Checking CLI Tools..."
echo "=============================================="

check_cli() {
    local name=$1
    if command -v "$name" &> /dev/null; then
        echo "✅ $name: $(which $name)"
    else
        echo "❌ $name: NOT INSTALLED"
    fi
}

check_cli "frida"
check_cli "jadx"
check_cli "apktool"
check_cli "semgrep"
check_cli "nuclei"
check_cli "adb"
check_cli "ollama"

echo ""
echo "=============================================="
echo "Setup Complete!"
echo "=============================================="
echo ""
echo "Next steps:"
echo "1. Restart Claude Desktop/Code to load new MCP servers"
echo "2. If any MCP servers show NOT FOUND, verify the paths"
echo "3. If any CLI tools show NOT INSTALLED, run:"
echo ""
echo "   brew install jadx apktool semgrep nuclei"
echo "   pip3 install frida-tools"
echo ""
echo "Your backup config is at: $BACKUP_FILE"
echo ""
