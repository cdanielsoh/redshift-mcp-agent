#!/bin/bash

# FastAPI Strands with Redshift MCP - Complete Deployment Script
# This script deploys the entire stack: CDK infrastructure, app servers, and frontend

set -e  # Exit on any error

echo "🚀 Starting complete deployment..."
echo "================================================"
echo "This will deploy:"
echo "  1. CDK Redshift Infrastructure"
echo "  2. FastAPI + MCP Servers"
echo "  3. Frontend Application"
echo "================================================"
echo ""

# Function to print section headers
print_section() {
    echo ""
    echo "🔧 $1"
    echo "================================================"
}

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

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

# Check prerequisites
print_section "Checking Prerequisites"

if ! command_exists "aws"; then
    echo "❌ AWS CLI is not installed. Please install it first."
    exit 1
fi

if ! command_exists "cdk"; then
    echo "❌ AWS CDK is not installed. Please install it first."
    exit 1
fi

if ! command_exists "node"; then
    echo "❌ Node.js is not installed. Please install it first."
    exit 1
fi

if ! command_exists "npm"; then
    echo "❌ npm is not installed. Please install it first."
    exit 1
fi

if ! command_exists "python3.12"; then
    echo "❌ Python 3.12 is not installed. Please install it first."
    exit 1
fi

echo "✅ All prerequisites are installed"

# Check AWS credentials
print_section "Checking AWS Credentials"

if ! aws sts get-caller-identity >/dev/null 2>&1; then
    echo "❌ AWS credentials are not configured. Please run 'aws configure' first."
    exit 1
fi

AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=$(aws configure get region || echo "us-west-2")
echo "✅ AWS credentials configured"
echo "   Account: $AWS_ACCOUNT"
echo "   Region: $AWS_REGION"

# Step 1: Deploy CDK Infrastructure
print_section "Step 1: Deploying CDK Redshift Infrastructure"

cd cdk-redshift

# Check if virtual environment exists, create if not
if [ ! -d ".venv" ]; then
    echo "📦 Creating Python virtual environment for CDK..."
    python3.12 -m venv .venv
fi

# Activate virtual environment and install dependencies
echo "📦 Installing CDK dependencies..."
source .venv/bin/activate
pip install -r requirements.txt >/dev/null 2>&1

# Bootstrap CDK if needed (only if not already bootstrapped)
echo "🔧 Checking CDK bootstrap status..."
if ! aws cloudformation describe-stacks --stack-name CDKToolkit --region $AWS_REGION >/dev/null 2>&1; then
    echo "🔧 Bootstrapping CDK..."
    cdk bootstrap
else
    echo "✅ CDK already bootstrapped"
fi

# Deploy the CDK stack
echo "🚀 Deploying Redshift CDK stack..."
cdk deploy --require-approval never

if [ $? -eq 0 ]; then
    echo "✅ CDK infrastructure deployed successfully"
else
    echo "❌ CDK deployment failed"
    exit 1
fi

# Return to root directory
cd ..

# Step 2: Deploy App Servers
print_section "Step 2: Starting App Servers (MCP + FastAPI)"

cd app

# Stop any existing servers
echo "🛑 Stopping any existing servers..."
./stop_servers.sh >/dev/null 2>&1 || true

# Start the servers
echo "🚀 Starting MCP and FastAPI servers..."
./start_servers.sh

if [ $? -eq 0 ]; then
    echo "✅ App servers started successfully"
else
    echo "❌ App servers failed to start"
    exit 1
fi

# Return to root directory
cd ..

# Step 3: Deploy Frontend
print_section "Step 3: Starting Frontend Application"

cd frontend

# Install frontend dependencies
echo "📦 Installing frontend dependencies..."
npm install >/dev/null 2>&1

# Check if frontend is already running
if check_port 3000; then
    echo "⚠️  Frontend is already running on port 3000"
    echo "   Stopping existing frontend..."
    pkill -f "npm.*start" || true
    sleep 2
fi

# Start the frontend
echo "🚀 Starting frontend application..."
./start_frontend.sh

# Wait for frontend to be ready
if ! wait_for_service "http://localhost:3000" "Frontend Application"; then
    echo "❌ Frontend failed to start"
    exit 1
fi

echo "✅ Frontend started successfully"

# Return to root directory
cd ..

# Final status check
print_section "Deployment Complete - Final Status Check"

echo "🔍 Checking all services..."

# Check CDK stack status
echo "📊 CDK Stack Status:"
cd cdk-redshift
source .venv/bin/activate
STACK_STATUS=$(aws cloudformation describe-stacks --stack-name SimpleRedshiftStack --query 'Stacks[0].StackStatus' --output text 2>/dev/null || echo "NOT_FOUND")
if [ "$STACK_STATUS" = "CREATE_COMPLETE" ] || [ "$STACK_STATUS" = "UPDATE_COMPLETE" ]; then
    echo "   ✅ Redshift Stack: $STACK_STATUS"
else
    echo "   ⚠️  Redshift Stack: $STACK_STATUS"
fi
cd ..

# Check app servers
echo "📊 App Servers Status:"
if curl -s http://localhost:8092/healthz >/dev/null 2>&1; then
    echo "   ✅ MCP Server: Running (port 8092)"
else
    echo "   ❌ MCP Server: Not responding"
fi

if curl -s http://localhost:8000/health >/dev/null 2>&1; then
    echo "   ✅ FastAPI Server: Running (port 8000)"
else
    echo "   ❌ FastAPI Server: Not responding"
fi

# Check frontend
echo "📊 Frontend Status:"
if curl -s http://localhost:3000 >/dev/null 2>&1; then
    echo "   ✅ Frontend: Running (port 3000)"
else
    echo "   ❌ Frontend: Not responding"
fi

echo ""
echo "🎉 Deployment Complete!"
echo "================================================"
echo "🌐 Application URLs:"
echo "   • Frontend:       http://localhost:3000"
echo "   • FastAPI API:    http://localhost:8000"
echo "   • Query Endpoint: http://localhost:8000/query"
echo "   • MCP Health:     http://localhost:8092/healthz"
echo ""
echo "📊 Database Info:"
echo "   • 8 Department Stores"
echo "   • 26 Sales Transactions"
echo "   • Schema: retail_analytics"
echo ""
echo "🛠️  Management Commands:"
echo "   • Stop all servers: ./app/stop_servers.sh"
echo "   • Check server status: ./app/check_servers.sh"
echo "   • View logs: tail -f app/logs/*.log"
echo ""
echo "💡 Test the system:"
echo "   curl -X POST http://localhost:8000/query \\"
echo "     -H \"Content-Type: application/json\" \\"
echo "     -d '{\"query\": \"How many stores do we have?\"}'"
echo ""
echo "🎯 Ready to use!"
