#!/bin/bash
# Build Node.js MCP servers that need compilation

echo "=============================================="
echo "Building Node.js MCP Servers"
echo "=============================================="

# Build mobile-mcp (TypeScript)
echo ""
echo "1. Building mobile-mcp..."
cd /Users/pradeepsuvarna/.claude/skills/mobile-mcp
if [ -f "package.json" ]; then
    echo "   Installing dependencies..."
    npm install
    echo "   Building TypeScript..."
    npm run build
    if [ -f "lib/index.js" ]; then
        echo "   ✅ mobile-mcp built successfully"
    else
        echo "   ❌ Build failed - lib/index.js not found"
    fi
else
    echo "   ❌ No package.json found"
fi

# Build mobsf-mcp-server
echo ""
echo "2. Checking mobsf-mcp-server..."
cd /Users/pradeepsuvarna/.claude/skills/mobsf-mcp-server
echo "   Directory contents:"
ls -la

if [ -f "package.json" ]; then
    echo "   Installing dependencies..."
    npm install
    
    # Check if it needs building
    if grep -q '"build"' package.json; then
        echo "   Building..."
        npm run build
    fi
    
    # Find the actual entry point
    echo "   Looking for entry point..."
    if [ -f "dist/index.js" ]; then
        echo "   ✅ Entry point: dist/index.js"
    elif [ -f "lib/index.js" ]; then
        echo "   ✅ Entry point: lib/index.js"
    elif [ -f "src/index.js" ]; then
        echo "   ✅ Entry point: src/index.js"
    elif [ -f "src/index.ts" ]; then
        echo "   ⚠️  TypeScript source found, building..."
        npm run build 2>/dev/null || npx tsc 2>/dev/null
    else
        echo "   🔍 Available JS files:"
        find . -name "*.js" -not -path "./node_modules/*" | head -10
    fi
fi

# Check phonepi-mcp
echo ""
echo "3. Checking phonepi-mcp..."
cd /Users/pradeepsuvarna/.claude/skills/phonepi-mcp
echo "   Directory contents:"
ls -la
if [ -d "server" ]; then
    cd server
    echo "   Server directory contents:"
    ls -la
    if [ -f "package.json" ]; then
        npm install
        npm run build 2>/dev/null
    fi
fi

echo ""
echo "=============================================="
echo "Build Complete!"
echo "=============================================="
echo ""
echo "Now run /mcp in Claude Code to reconnect"
