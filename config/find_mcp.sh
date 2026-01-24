#!/bin/bash
# Find actual MCP entry points for all installed servers

SKILLS_DIR="/Users/pradeepsuvarna/.claude/skills"

echo "=============================================="
echo "Finding MCP Entry Points"
echo "=============================================="

find_entry_point() {
    local name=$1
    local dir="$SKILLS_DIR/$name"
    
    echo ""
    echo "📦 $name"
    echo "   Path: $dir"
    
    if [ ! -d "$dir" ]; then
        echo "   ❌ Directory not found"
        return
    fi
    
    # Check for common entry points
    if [ -f "$dir/main.py" ]; then
        echo "   ✅ Entry: main.py"
        echo "   Command: $dir/venv/bin/python $dir/main.py"
    elif [ -f "$dir/server.py" ]; then
        echo "   ✅ Entry: server.py"
        echo "   Command: $dir/venv/bin/python $dir/server.py"
    elif [ -f "$dir/index.js" ]; then
        echo "   ✅ Entry: index.js (Node.js)"
        echo "   Command: node $dir/index.js"
    elif [ -f "$dir/src/index.js" ]; then
        echo "   ✅ Entry: src/index.js (Node.js)"
        echo "   Command: node $dir/src/index.js"
    elif [ -f "$dir/dist/index.js" ]; then
        echo "   ✅ Entry: dist/index.js (Node.js built)"
        echo "   Command: node $dir/dist/index.js"
    else
        # List Python files in root
        echo "   🔍 Python files in root:"
        ls -la "$dir"/*.py 2>/dev/null | awk '{print "      " $NF}'
        
        # Check for module structure
        echo "   🔍 Possible modules:"
        ls -d "$dir"/*/ 2>/dev/null | while read subdir; do
            if [ -f "$subdir/__init__.py" ] || [ -f "$subdir/__main__.py" ]; then
                modname=$(basename "$subdir")
                echo "      -m $modname"
            fi
        done
        
        # Check package.json for Node.js
        if [ -f "$dir/package.json" ]; then
            echo "   🔍 package.json main:"
            grep '"main"' "$dir/package.json" 2>/dev/null | head -1
        fi
    fi
    
    # Check if venv exists
    if [ -d "$dir/venv" ]; then
        echo "   🐍 venv: exists"
    elif [ -d "$dir/node_modules" ]; then
        echo "   📦 node_modules: exists"
    fi
}

# Check all MCP servers
find_entry_point "android-mcp-server"
find_entry_point "mobsf-mcp-server"
find_entry_point "apktool-mcp-server"
find_entry_point "ghidramcp"
find_entry_point "lauriewired-ghidramcp"
find_entry_point "APK-Security-Guard-MCP-Suite"
find_entry_point "mobile-mcp"
find_entry_point "phone-mcp"
find_entry_point "phonepi-mcp"

echo ""
echo "=============================================="
echo "Detailed File Listing"
echo "=============================================="

for server in android-mcp-server apktool-mcp-server APK-Security-Guard-MCP-Suite phone-mcp; do
    echo ""
    echo "=== $server ==="
    ls -la "$SKILLS_DIR/$server"/*.py "$SKILLS_DIR/$server"/src/*.py 2>/dev/null | head -5
    
    # Check for pyproject.toml or setup.py
    if [ -f "$SKILLS_DIR/$server/pyproject.toml" ]; then
        echo "   Has pyproject.toml - check for entry points:"
        grep -A5 "\[project.scripts\]" "$SKILLS_DIR/$server/pyproject.toml" 2>/dev/null
        grep -A5 "entry_points" "$SKILLS_DIR/$server/pyproject.toml" 2>/dev/null
    fi
done

echo ""
echo "=============================================="
echo "Node.js Servers"
echo "=============================================="

for server in mobsf-mcp-server mobile-mcp phonepi-mcp; do
    echo ""
    echo "=== $server ==="
    if [ -f "$SKILLS_DIR/$server/package.json" ]; then
        echo "   main: $(grep '"main"' "$SKILLS_DIR/$server/package.json")"
        echo "   bin: $(grep -A2 '"bin"' "$SKILLS_DIR/$server/package.json")"
    fi
    ls "$SKILLS_DIR/$server"/*.js "$SKILLS_DIR/$server"/src/*.js "$SKILLS_DIR/$server"/dist/*.js 2>/dev/null | head -3
done

echo ""
echo "=============================================="
echo "Done! Use this info to update .mcp.json"
echo "=============================================="
