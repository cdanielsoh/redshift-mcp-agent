#!/bin/bash

# Create logs directory if it doesn't exist
mkdir -p logs

# Activate virtual environment if it exists
if [ -d ".venv" ]; then
    echo "Activating virtual environment..." | tee logs/fastapi_server.log
    source .venv/bin/activate
fi

# Start the FastAPI server with logging
echo "Starting FastAPI server at $(date)" | tee -a logs/fastapi_server.log
echo "Command: python3.12 main.py" | tee -a logs/fastapi_server.log

# Start the server and redirect output to log file
python3.12 main.py >> logs/fastapi_server.log 2>&1 &

# Store the PID
FASTAPI_PID=$!
echo $FASTAPI_PID > logs/fastapi_server.pid
echo "FastAPI server started with PID: $FASTAPI_PID" | tee -a logs/fastapi_server.log

# Wait a moment and check if the process is still running
sleep 3
if kill -0 $FASTAPI_PID 2>/dev/null; then
    echo "FastAPI server is running successfully" | tee -a logs/fastapi_server.log
else
    echo "FastAPI server failed to start or crashed" | tee -a logs/fastapi_server.log
    exit 1
fi
