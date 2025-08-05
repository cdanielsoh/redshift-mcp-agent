#!/bin/bash

# Stop All Services Script
# This script stops all running services: app servers and frontend

echo "🛑 Stopping all services..."
echo "================================================"

# Stop app servers (MCP + FastAPI)
echo "1️⃣  Stopping App Servers..."
cd app
./stop_servers.sh
cd ..

# Stop frontend
echo "2️⃣  Stopping Frontend..."
echo "   Stopping frontend processes..."
pkill -f "npm.*start" 2>/dev/null || true
pkill -f "node.*start" 2>/dev/null || true
sleep 2

# Verify all services are stopped
echo ""
echo "🔍 Verifying services are stopped..."

# Check MCP server
if lsof -Pi :8092 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "   ⚠️  MCP Server still running on port 8092"
else
    echo "   ✅ MCP Server stopped"
fi

# Check FastAPI server
if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "   ⚠️  FastAPI Server still running on port 8000"
else
    echo "   ✅ FastAPI Server stopped"
fi

# Check frontend
if lsof -Pi :3000 -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "   ⚠️  Frontend still running on port 3000"
else
    echo "   ✅ Frontend stopped"
fi

echo ""
echo "✅ All services stopped!"
echo ""
echo "💡 To start everything again, run: ./deploy.sh"
