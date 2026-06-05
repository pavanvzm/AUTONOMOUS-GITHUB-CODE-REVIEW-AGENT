#!/bin/bash
# Development startup script for Reviewer

set -e

echo "🚀 Starting Reviewer in development mode..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "✅ Created .env file. Please edit it with your credentials before continuing."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d venv ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt

# Start MCP server in background
echo "🔧 Starting MCP server..."
python -m app.mcp.server &
MCP_PID=$!

# Wait a moment for MCP to start
sleep 2

# Start FastAPI server
echo "🌐 Starting FastAPI server on http://localhost:8000..."
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Cleanup on exit
trap "kill $MCP_PID 2>/dev/null || true" EXIT
