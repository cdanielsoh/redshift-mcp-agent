#!/bin/bash

# Start Servers Script
# This script starts the MCP server first, then the FastAPI server
# The order is important because FastAPI needs the MCP server to be running during initialization

set -e  # Exit on any error

echo "🚀 Starting servers in correct order..."
echo "================================================"

# Function to check if a port is in use
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        return 0  # Port is in use
    else
        return 1  # Port is free
    fi
}

# Function to wait for a service to be ready
wait_for_service() {
    local url=$1
    local service_name=$2
    local max_attempts=30
    local attempt=1
    
    echo "⏳ Waiting for $service_name to be ready..."
    
    while [ $attempt -le $max_attempts ]; do
        if curl -s "$url" >/dev/null 2>&1; then
            echo "✅ $service_name is ready!"
            return 0
        fi
        
        echo "   Attempt $attempt/$max_attempts - $service_name not ready yet..."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    echo "❌ $service_name failed to start after $max_attempts attempts"
    return 1
}

# Check if MCP server is already running
if check_port 8092; then
    echo "⚠️  MCP server is already running on port 8092"
    echo "   Stopping existing servers..."
    ./stop_servers.sh
    sleep 2
fi

# Check if FastAPI server is already running
if check_port 8000; then
    echo "⚠️  FastAPI server is already running on port 8000"
    echo "   Stopping existing servers..."
    ./stop_servers.sh
    sleep 2
fi

echo ""
echo "1️⃣  Starting MCP Server (Redshift MCP Server on port 8092)..."
echo "================================================"

# Start MCP server
./start_mcp_server.sh

# Wait for MCP server to be ready
if ! wait_for_service "http://localhost:8092/healthz" "MCP Server"; then
    echo "❌ Failed to start MCP server. Exiting."
    exit 1
fi

echo ""
echo "2️⃣  Starting FastAPI Server (port 8000)..."
echo "================================================"

# Start FastAPI server
./start_fastapi_server.sh

# Wait for FastAPI server to be ready
if ! wait_for_service "http://localhost:8000/health" "FastAPI Server"; then
    echo "❌ Failed to start FastAPI server. Exiting."
    exit 1
fi

echo ""
echo "🎉 All servers started successfully!"
echo "================================================"
echo "📊 Server Status:"
echo "   • MCP Server:    http://localhost:8092/healthz"
echo "   • FastAPI Server: http://localhost:8000/health"
echo "   • Query Endpoint: http://localhost:8000/query"
echo ""
echo "💡 To stop all servers, run: ./stop_servers.sh"
echo "💡 To check server status, run: ./check_servers.sh"
