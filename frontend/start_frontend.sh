#!/bin/bash

# Start Frontend Script for EC2 Instance
# This script starts the React frontend and makes it accessible from external networks

set -e

echo "🚀 Starting Frontend Application"
echo "================================"

# Change to frontend directory
cd /home/ec2-user/fastapi-strands-with-redshift-mcp/frontend

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

# Get the EC2 instance's private IP
PRIVATE_IP=$(hostname -I | awk '{print $1}')
echo "🌐 EC2 Private IP: $PRIVATE_IP"

# Check if FastAPI backend is running
if ! curl -s http://localhost:8000/health > /dev/null; then
    echo "⚠️  Warning: FastAPI backend doesn't seem to be running on port 8000"
    echo "   Make sure to start the backend first with: ./start_fastapi_server.sh"
fi

echo "🔧 Starting React development server..."
echo "   - Frontend will be available on port 3000"
echo "   - Backend proxy configured for localhost:8000"
echo "   - Access from your local machine using EC2's public IP:3000"
echo ""
echo "📝 To access from your local environment:"
echo "   1. Make sure EC2 security group allows inbound traffic on port 3000"
echo "   2. Use the EC2 public IP address: http://[EC2-PUBLIC-IP]:3000"
echo ""
echo "🛑 Press Ctrl+C to stop the server"
echo ""

# Set environment variables for React
export HOST=0.0.0.0
export PORT=3000
export REACT_APP_API_URL=http://localhost:8000

# Start the React development server
npm start
