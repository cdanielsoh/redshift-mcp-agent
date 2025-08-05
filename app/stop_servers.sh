#!/bin/bash

echo "Stopping servers..."

# Stop MCP server
if [ -f logs/mcp_server.pid ]; then
    MCP_PID=$(cat logs/mcp_server.pid)
    if kill -0 $MCP_PID 2>/dev/null; then
        echo "Stopping MCP server (PID: $MCP_PID)"
        kill $MCP_PID
        echo "MCP server stopped at $(date)" >> logs/mcp_server.log
    else
        echo "MCP server was not running"
    fi
    rm -f logs/mcp_server.pid
fi

# Stop FastAPI server
if [ -f logs/fastapi_server.pid ]; then
    FASTAPI_PID=$(cat logs/fastapi_server.pid)
    if kill -0 $FASTAPI_PID 2>/dev/null; then
        echo "Stopping FastAPI server (PID: $FASTAPI_PID)"
        kill $FASTAPI_PID
        echo "FastAPI server stopped at $(date)" >> logs/fastapi_server.log
    else
        echo "FastAPI server was not running"
    fi
    rm -f logs/fastapi_server.pid
fi

echo "All servers stopped"
