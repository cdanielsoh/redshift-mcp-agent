# FastAPI Strands with Redshift MCP

This directory contains the complete FastAPI application with Strands agent integration and Redshift MCP server.

## 🚀 Quick Start

```bash
# Start all servers (MCP first, then FastAPI)
./start_servers.sh

# Stop all servers
./stop_servers.sh

# Check server status
./check_servers.sh
```

## 📁 Directory Structure

```
app/
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── .venv/                      # Python virtual environment
├── main.py                     # FastAPI application
├── agent.py                    # Strands agent with MCP integration
├── mcp_utils.py                # MCP client utilities
├── start_servers.sh            # Start all servers (recommended)
├── start_fastapi_server.sh     # Start FastAPI server only
├── start_mcp_server.sh         # Start MCP server only
├── stop_servers.sh             # Stop all servers
├── check_servers.sh            # Check server status
└── logs/                       # Server logs
    ├── fastapi_server.log      # FastAPI server logs
    ├── fastapi_server.pid      # FastAPI server PID
    ├── mcp_server.log          # MCP server logs
    └── mcp_server.pid          # MCP server PID
```

## 🔧 Server Details

### MCP Server (Port 8092)
- **Purpose**: Provides Redshift database access via MCP protocol
- **Health Check**: http://localhost:8092/healthz
- **Technology**: AWS Labs Redshift MCP Server via supergateway

### FastAPI Server (Port 8000)
- **Purpose**: Main application server with Strands agent
- **Health Check**: http://localhost:8000/health
- **Query Endpoint**: http://localhost:8000/query
- **Technology**: FastAPI + Strands + MCP integration

## 📊 Usage

### Query the Database
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "How many stores do we have?"}'
```

### Check Health
```bash
# FastAPI server
curl http://localhost:8000/health

# MCP server
curl http://localhost:8092/healthz
```

## 🔄 Startup Order

**Important**: The MCP server must start before the FastAPI server because the FastAPI server connects to the MCP server during initialization.

1. 🟦 MCP Server starts (port 8092)
2. ⏳ Wait for MCP server to be healthy
3. 🟩 FastAPI Server starts (port 8000)
4. ⏳ Wait for FastAPI server to be healthy
5. ✅ Both servers ready

## 🗄️ Database

The application connects to a Redshift cluster with sample retail analytics data:
- **8 department stores** (Nordstrom, Macy's, Bloomingdale's, etc.)
- **26 sales transactions** across various product categories
- **Schema**: `retail_analytics` with `stores` and `sales` tables

## 🛠️ Development

### Install Dependencies
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### Run Individual Components
```bash
# Start MCP server only
./start_mcp_server.sh

# Start FastAPI server only (requires MCP server running)
./start_fastapi_server.sh
```

### View Logs
```bash
# FastAPI logs
tail -f logs/fastapi_server.log

# MCP server logs
tail -f logs/mcp_server.log
```
