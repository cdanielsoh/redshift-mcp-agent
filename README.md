# FastAPI Strands with Redshift MCP

A complete AI-powered retail analytics application that combines **FastAPI**, **Strands Agents**, **Amazon Redshift**, and **Model Context Protocol (MCP)** to provide natural language querying of retail data.

![Frontend Screenshot](images/screenshot.png)

## 🌟 Features

- **🤖 Natural Language Queries**: Ask questions about your retail data in plain English
- **📊 Real-time Analytics**: Query live Redshift data through MCP protocol
- **🏗️ Infrastructure as Code**: Complete AWS CDK deployment with automated permissions
- **🎨 Modern Frontend**: React-based UI for interactive data exploration
- **🔧 Automated Deployment**: Single command deployment of entire stack
- **📈 Sample Data**: Pre-loaded with 8 department stores and 26 sales transactions

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   FastAPI       │    │   Amazon        │
│   (React)       │◄──►│   + Strands     │◄──►│   Redshift      │
│   Port 3000     │    │   Port 8000     │    │   (CDK)         │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   MCP Server    │
                       │   (Redshift)    │
                       │   Port 8092     │
                       └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- **AWS CLI** configured with appropriate permissions
- **AWS CDK** installed (`npm install -g aws-cdk`)
- **Node.js** 18+ and **npm**
- **Python 3.12**
- **Git**

### One-Command Deployment

```bash
# Clone the repository
git clone https://github.com/cdanielsoh/redshift-mcp-agent.git
cd redshift-mcp-agent

# Deploy everything (CDK + App + Frontend)
./deploy.sh
```

The deployment script will:
1. 🏗️ Deploy Redshift infrastructure via CDK
2. 🚀 Start MCP and FastAPI servers
3. 🎨 Launch the frontend application

### Manual Deployment

If you prefer step-by-step deployment:

```bash
# 1. Deploy CDK Infrastructure
cd cdk-redshift
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cdk bootstrap  # Only needed once per account/region
cdk deploy --require-approval never
cd ..

# 2. Start App Servers
cd app
./start_servers.sh
cd ..

# 3. Start Frontend
cd frontend
npm install
./start_frontend.sh
cd ..
```

## 🎯 Usage

### Web Interface

Open your browser to **http://localhost:3000** and start asking questions:

- "How many stores do we have?"
- "What's the total revenue from all sales?"
- "Show me the top 3 most expensive transactions"
- "Which stores are in New York?"

### API Endpoint

Query directly via the REST API:

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "How many stores do we have in our retail database?"}'
```

### Health Checks

```bash
# FastAPI server
curl http://localhost:8000/health

# MCP server
curl http://localhost:8092/healthz

# Frontend
curl http://localhost:3000
```

## 📊 Sample Data

The application comes pre-loaded with realistic retail data:

### 🏪 Department Stores (8 total)
- **Nordstrom Downtown** (Seattle, WA) - Premium Department Store
- **Macy's Herald Square** (New York, NY) - Traditional Department Store  
- **Bloomingdale's SoHo** (New York, NY) - Luxury Department Store
- **Dillard's Galleria** (Dallas, TX) - Regional Department Store
- **Saks Fifth Avenue** (Beverly Hills, CA) - Luxury Department Store
- **Neiman Marcus** (Dallas, TX) - Luxury Department Store
- **Lord & Taylor** (Boston, MA) - Traditional Department Store
- **Bergdorf Goodman** (New York, NY) - Ultra-Luxury Department Store

### 🛍️ Sales Transactions (26 total)
- **Categories**: Women's Apparel, Men's Apparel, Shoes, Accessories, Beauty, Home, Jewelry
- **Brands**: Calvin Klein, Ralph Lauren, Hugo Boss, Nike, Coach, Tiffany & Co, and more
- **Price Range**: $89.99 - $2,249.99
- **Total Revenue**: $9,699.52

## 📁 Project Structure

```
fastapi-strands-with-redshift-mcp/
├── README.md                    # This file
├── deploy.sh                    # 🚀 One-command deployment
├── stop_all.sh                  # 🛑 Stop all services
├── images/
│   └── screenshot.png           # Frontend screenshot
├── app/                         # FastAPI + MCP servers
│   ├── README.md               # App-specific documentation
│   ├── main.py                 # FastAPI application
│   ├── agent.py                # Strands agent with MCP integration
│   ├── mcp_utils.py            # MCP client utilities
│   ├── start_servers.sh        # Start app servers
│   ├── stop_servers.sh         # Stop app servers
│   ├── .venv/                  # Python 3.12 virtual environment
│   └── logs/                   # Server logs
├── cdk-redshift/               # AWS CDK infrastructure
│   ├── app.py                  # CDK app entry point
│   ├── cdk_redshift/
│   │   └── simple_redshift_stack.py  # Main CDK stack
│   ├── lambda/
│   │   └── redshift_permissions_handler.py  # Lambda for DB permissions
│   └── deploy.sh               # CDK-only deployment
├── frontend/                   # React frontend
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── start_frontend.sh       # Frontend startup script
└── .gitignore
```

## 🔧 Management Commands

### Start/Stop Services

```bash
# Start everything
./deploy.sh

# Stop everything  
./stop_all.sh

# Check status of all services
./status.sh

# Start only app servers
./app/start_servers.sh

# Stop only app servers
./app/stop_servers.sh

# Check server status
./app/check_servers.sh
```

### View Logs

```bash
# FastAPI server logs
tail -f app/logs/fastapi_server.log

# MCP server logs  
tail -f app/logs/mcp_server.log

# All logs
tail -f app/logs/*.log
```

### CDK Management

```bash
cd cdk-redshift

# View CDK diff
cdk diff

# Destroy infrastructure (⚠️ This will delete your Redshift cluster)
cdk destroy
```

## 🛠️ Development

### Adding New Queries

The system uses Strands Agents with MCP integration. The agent automatically:
- Discovers available Redshift clusters
- Explores database schemas and tables
- Generates appropriate SQL queries
- Returns natural language responses

### Modifying Sample Data

Edit the Lambda function in `cdk-redshift/lambda/redshift_permissions_handler.py` to modify the sample data, then redeploy:

```bash
cd cdk-redshift
cdk deploy
```

### Frontend Customization

The frontend is a standard React application:

```bash
cd frontend
npm install
npm start  # Development mode
npm run build  # Production build
```

## 🔐 Security & Permissions

### AWS IAM Permissions Required

The deployment requires these AWS permissions:
- **CloudFormation**: Full access for CDK deployment
- **Redshift**: Cluster management and Data API access
- **Secrets Manager**: For database credentials
- **Lambda**: For custom resource functions
- **VPC/EC2**: For networking components
- **IAM**: For role creation and management

### Database Security

- **Encryption**: All data encrypted at rest and in transit
- **IAM Authentication**: Uses IAM roles instead of database passwords
- **VPC**: Redshift cluster deployed in private subnets
- **Security Groups**: Restricted network access

## 🌐 Deployment Environments

### Development
- Single-node Redshift cluster (ra3.large)
- Minimal backup retention (1 day)
- Public accessibility for development

### Production Considerations
- Multi-node Redshift cluster
- Extended backup retention
- Private subnet deployment
- Enhanced monitoring and alerting

## 🐛 Troubleshooting

### Common Issues

**MCP Server fails to start:**
```bash
# Check AWS credentials
aws sts get-caller-identity

# Check Redshift cluster status
aws redshift describe-clusters
```

**FastAPI server can't connect to MCP:**
```bash
# Ensure MCP server starts first
./app/stop_servers.sh
./app/start_servers.sh
```

**Frontend can't reach API:**
```bash
# Check if FastAPI is running
curl http://localhost:8000/health
```

### Log Analysis

```bash
# Check for errors in logs
grep -i error app/logs/*.log

# Monitor real-time logs
tail -f app/logs/fastapi_server.log
```

## 📚 Technology Stack

- **Backend**: FastAPI, Strands Agents, Python 3.12
- **Database**: Amazon Redshift with sample retail data
- **Protocol**: Model Context Protocol (MCP) for database access
- **Infrastructure**: AWS CDK (Python), CloudFormation
- **Frontend**: React, TypeScript, Tailwind CSS
- **Deployment**: Bash scripts, automated startup sequences

---

**Ready to explore your retail data with AI? Run `./deploy.sh` and start asking questions!** 🚀
