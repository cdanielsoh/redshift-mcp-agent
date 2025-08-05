#!/bin/bash

# Create logs directory if it doesn't exist
mkdir -p logs

# Start the MCP server with logging
echo "Starting MCP server at $(date)" | tee logs/mcp_server.log
echo "Command: npx -y supergateway --stdio \"uvx awslabs.redshift-mcp-server@latest\" --outputTransport streamableHttp --port 8092 --cors --healthEndpoint /healthz" | tee -a logs/mcp_server.log

# Start the server and redirect output to log file
# Use EC2 instance credentials (IAM role) and us-west-2 region where the cluster is deployed
# Configure with our specific Redshift cluster details
AWS_REGION=us-west-2 \
REDSHIFT_CLUSTER_IDENTIFIER=redshiftcluster-a1wspw9o3mwv \
REDSHIFT_DATABASE=sampledb \
REDSHIFT_SECRET_ARN=arn:aws:secretsmanager:us-west-2:921157070754:secret:RedshiftMasterUserSecret54A-FKgkzUFAlS5Q-8UIZin \
npx -y supergateway \
    --stdio "uvx awslabs.redshift-mcp-server@latest" \
    --outputTransport streamableHttp \
    --port 8092 --cors \
    --healthEndpoint /healthz \
    --stateful \
    --sessionTimeout 60000 \
    >> logs/mcp_server.log 2>&1 &

# Store the PID
MCP_PID=$!
echo $MCP_PID > logs/mcp_server.pid
echo "MCP server started with PID: $MCP_PID" | tee -a logs/mcp_server.log

# Wait a moment and check if the process is still running
sleep 3
if kill -0 $MCP_PID 2>/dev/null; then
    echo "MCP server is running successfully" | tee -a logs/mcp_server.log
else
    echo "MCP server failed to start or crashed" | tee -a logs/mcp_server.log
    exit 1
fi
