#!/bin/bash

# Status Check Script
# This script checks the status of all services

echo "📊 FastAPI Strands with Redshift MCP - Status Check"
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

# Function to check service health
check_service_health() {
    local url=$1
    local service_name=$2
    
    if curl -s "$url" >/dev/null 2>&1; then
        echo "   ✅ $service_name: Healthy"
        return 0
    else
        echo "   ❌ $service_name: Not responding"
        return 1
    fi
}

# Check CDK Stack
echo "🏗️  CDK Infrastructure:"
if command -v aws >/dev/null 2>&1; then
    STACK_STATUS=$(aws cloudformation describe-stacks --stack-name SimpleRedshiftStack --query 'Stacks[0].StackStatus' --output text 2>/dev/null || echo "NOT_FOUND")
    if [ "$STACK_STATUS" = "CREATE_COMPLETE" ] || [ "$STACK_STATUS" = "UPDATE_COMPLETE" ]; then
        echo "   ✅ Redshift Stack: $STACK_STATUS"
    elif [ "$STACK_STATUS" = "NOT_FOUND" ]; then
        echo "   ❌ Redshift Stack: Not deployed"
    else
        echo "   ⚠️  Redshift Stack: $STACK_STATUS"
    fi
else
    echo "   ⚠️  AWS CLI not available"
fi

# Check App Servers
echo ""
echo "🖥️  App Servers:"

# MCP Server
if check_port 8092; then
    check_service_health "http://localhost:8092/healthz" "MCP Server (port 8092)"
else
    echo "   ❌ MCP Server: Not running"
fi

# FastAPI Server
if check_port 8000; then
    check_service_health "http://localhost:8000/health" "FastAPI Server (port 8000)"
else
    echo "   ❌ FastAPI Server: Not running"
fi

# Check Frontend
echo ""
echo "🌐 Frontend:"
if check_port 3000; then
    check_service_health "http://localhost:3000" "Frontend (port 3000)"
else
    echo "   ❌ Frontend: Not running"
fi

# Summary
echo ""
echo "📋 Quick Actions:"
echo "   • Start everything: ./deploy.sh"
echo "   • Stop everything: ./stop_all.sh"
echo "   • View logs: tail -f app/logs/*.log"
echo ""

# Test query if FastAPI is running
if check_port 8000 && curl -s http://localhost:8000/health >/dev/null 2>&1; then
    echo "🧪 Test Query:"
    echo "   curl -X POST http://localhost:8000/query \\"
    echo "     -H \"Content-Type: application/json\" \\"
    echo "     -d '{\"query\": \"How many stores do we have?\"}'"
fi
