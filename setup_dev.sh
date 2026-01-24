#!/bin/bash
# DroidGuard AI - Development Setup Script
# Automatically sets up virtual environments and dependencies

set -e  # Exit on error

echo "🚀 DroidGuard AI - Development Environment Setup"
echo "=================================================="
echo ""

# Check prerequisites
echo "📋 Checking prerequisites..."
command -v python3 >/dev/null 2>&1 || { echo "❌ python3 is required but not installed."; exit 1; }
command -v npm >/dev/null 2>&1 || { echo "❌ npm is required but not installed."; exit 1; }
command -v docker >/dev/null 2>&1 || { echo "❌ docker is required but not installed."; exit 1; }
echo "✅ Prerequisites check passed"
echo ""

# Start Docker services
echo "🐳 Starting Docker services..."
docker compose up -d
echo "✅ Docker services started"
echo ""

# Wait for PostgreSQL to be ready
echo "⏳ Waiting for PostgreSQL to be ready..."
for i in {1..30}; do
    if docker exec droidguard-postgres pg_isready -U droidguard >/dev/null 2>&1; then
        echo "✅ PostgreSQL is ready"
        break
    fi
    if [ $i -eq 30 ]; then
        echo "❌ PostgreSQL failed to start"
        exit 1
    fi
    sleep 1
done
echo ""

# Backend setup
echo "📦 Setting up Backend..."
cd backend

if [ -d "venv" ]; then
    echo "⚠️  Backend venv already exists, skipping creation"
else
    echo "   Creating virtual environment..."
    python3 -m venv venv
fi

echo "   Installing dependencies..."
source venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt

echo "   Running database migrations..."
alembic upgrade head

deactivate
cd ..
echo "✅ Backend setup complete"
echo ""

# CLI setup
echo "📦 Setting up CLI..."
cd cli

if [ -d "venv" ]; then
    echo "⚠️  CLI venv already exists, skipping creation"
else
    echo "   Creating virtual environment..."
    python3 -m venv venv
fi

echo "   Installing CLI package..."
source venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -e .

deactivate
cd ..
echo "✅ CLI setup complete"
echo ""

# Frontend setup
echo "📦 Setting up Frontend..."
cd frontend

if [ -d "node_modules" ]; then
    echo "⚠️  node_modules already exists, skipping npm install"
else
    echo "   Installing npm dependencies..."
    npm install --silent
fi

cd ..
echo "✅ Frontend setup complete"
echo ""

# Summary
echo "=========================================="
echo "✅ Development environment setup complete!"
echo "=========================================="
echo ""
echo "📚 To start development:"
echo ""
echo "  Backend (Terminal 1):"
echo "    cd backend"
echo "    source venv/bin/activate"
echo "    uvicorn app.main:app --reload --port 8000"
echo ""
echo "  Frontend (Terminal 2):"
echo "    cd frontend"
echo "    npm run dev"
echo ""
echo "  CLI (Terminal 3):"
echo "    cd cli"
echo "    source venv/bin/activate"
echo "    droidguard --help"
echo ""
echo "🌐 Access Points:"
echo "  - Backend API:  http://localhost:8000"
echo "  - Frontend UI:  http://localhost:3000"
echo "  - API Docs:     http://localhost:8000/docs"
echo "  - MobSF:        http://localhost:8001"
echo ""
echo "📊 Docker Services:"
echo "  - PostgreSQL:   localhost:5432"
echo "  - Redis:        localhost:6379"
echo "  - Qdrant:       localhost:6333"
echo ""
echo "💡 Tip: Run 'docker compose ps' to check service status"
echo ""
