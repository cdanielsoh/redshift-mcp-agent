#!/bin/bash

echo "Checking server status..."

# Check MCP server
if [ -f logs/mcp_server.pid ]; then
    MCP_PID=$(cat logs/mcp_server.pid)
    if kill -0 $MCP_PID 2>/dev/null; then
        echo "✓ MCP server is running (PID: $MCP_PID)"
        echo "  Health check: curl -s http://localhost:8092/healthz"
        curl -s http://localhost:8092/healthz || echo "  Health check failed"
    else
        echo "✗ MCP server is not running (PID file exists but process is dead)"
    fi
else
    echo "✗ MCP server PID file not found"
fi

echo ""

# Check FastAPI server
if [ -f logs/fastapi_server.pid ]; then
    FASTAPI_PID=$(cat logs/fastapi_server.pid)
    if kill -0 $FASTAPI_PID 2>/dev/null; then
        echo "✓ FastAPI server is running (PID: $FASTAPI_PID)"
        echo "  Health check: curl -s http://localhost:8000/health"
        curl -s http://localhost:8000/health | python -m json.tool 2>/dev/null || echo "  Health check failed"
    else
        echo "✗ FastAPI server is not running (PID file exists but process is dead)"
    fi
else
    echo "✗ FastAPI server PID file not found"
fi

echo ""
echo "Recent log entries:"
echo "--- MCP Server Log (last 5 lines) ---"
if [ -f logs/mcp_server.log ]; then
    tail -5 logs/mcp_server.log
else
    echo "No MCP server log found"
fi

echo ""
echo "--- FastAPI Server Log (last 5 lines) ---"
if [ -f logs/fastapi_server.log ]; then
    tail -5 logs/fastapi_server.log
else
    echo "No FastAPI server log found"
fi
