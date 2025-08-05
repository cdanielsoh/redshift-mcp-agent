import asyncio
import json
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from agent import strands_agent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger(__name__)

class QueryRequest(BaseModel):
    query: str
    stream: bool = False

class QueryResponse(BaseModel):
    response: str

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle"""
    logger.info("Starting FastAPI application with Strands MCP agent")
    yield
    logger.info("Shutting down application")
    strands_agent.cleanup()

# Create FastAPI app
app = FastAPI(
    title="Strands Agent with MCP Tools",
    description="FastAPI application that streams responses from a Strands agent using MCP server tools",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "message": "Strands Agent with MCP Tools is running",
        "status": "healthy"
    }

@app.get("/health")
async def health_check():
    """Detailed health check"""
    # Ensure default session is initialized for health check
    await strands_agent._ensure_default_session_initialized()
    
    return {
        "status": "healthy",
        "agent_initialized": strands_agent.agent is not None,
        "mcp_clients_available": len(strands_agent.mcp_clients) > 0,
        "mcp_clients_count": len(strands_agent.mcp_clients)
    }

async def generate_stream_response(query: str) -> AsyncGenerator[str, None]:
    """Generate streaming response in Server-Sent Events format"""
    try:
        async for event in strands_agent.stream_response(query):
            # Format as Server-Sent Events
            event_data = json.dumps(event)
            yield f"data: {event_data}\n\n"
        
        # Send completion event
        yield f"data: {json.dumps({'type': 'complete', 'data': 'Stream completed'})}\n\n"
        
    except Exception as e:
        logger.error(f"Error in generate_stream_response: {e}")
        error_event = json.dumps({
            "type": "error",
            "data": f"Stream error: {str(e)}"
        })
        yield f"data: {error_event}\n\n"

@app.post("/query")
async def query_agent(request: QueryRequest):
    """Query the agent with optional streaming"""
    try:
        if not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        if request.stream:
            # Return streaming response
            return StreamingResponse(
                generate_stream_response(request.query),
                media_type="text/plain",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Content-Type": "text/event-stream"
                }
            )
        else:
            # Return complete response (collect all streaming data)
            response_parts = []
            async for event in strands_agent.stream_response(request.query):
                if event.get("type") == "text":
                    response_parts.append(event.get("data", ""))
            
            complete_response = "".join(response_parts)
            return QueryResponse(response=complete_response)
            
    except Exception as e:
        logger.error(f"Error in query_agent: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.get("/query/stream/{query}")
async def query_agent_stream_get(query: str):
    """Stream agent response via GET (for EventSource compatibility)"""
    try:
        if not query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # URL decode the query
        from urllib.parse import unquote
        decoded_query = unquote(query)
        
        return StreamingResponse(
            generate_stream_response(decoded_query),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*",
            }
        )
        
    except Exception as e:
        logger.error(f"Error in query_agent_stream_get: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.post("/query/stream")
async def query_agent_stream(request: QueryRequest):
    """Stream agent response (dedicated streaming endpoint)"""
    try:
        if not request.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        return StreamingResponse(
            generate_stream_response(request.query),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Cache-Control"
            }
        )
        
    except Exception as e:
        logger.error(f"Error in query_agent_stream: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time streaming"""
    await websocket.accept()
    logger.info("WebSocket connection established")
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            logger.info(f"Received WebSocket message: {data}")
            
            try:
                message = json.loads(data)
                query = message.get("query", "")
                session_id = message.get("session_id")
                
                if not query.strip():
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": "Query cannot be empty"
                    }))
                    continue
                
                # Create or get session
                if session_id is None:
                    session_id = strands_agent.create_session()
                    await websocket.send_text(json.dumps({
                        "type": "session_created",
                        "session_id": session_id
                    }))
                
                # Stream response through WebSocket with session
                async for event in strands_agent.stream_response(query, session_id):
                    # Send each event as a separate WebSocket message
                    if event.get("type") == "text":
                        await websocket.send_text(json.dumps({
                            "type": "text_chunk",
                            "content": event.get("data", "")
                        }))
                    elif event.get("type") == "tool_use":
                        await websocket.send_text(json.dumps({
                            "type": "tool_use",
                            "tool_name": event.get("tool_name"),
                            "tool_id": event.get("tool_id"),
                            "tool_params": event.get("tool_params", {})
                        }))
                    elif event.get("type") == "tool_params":
                        await websocket.send_text(json.dumps({
                            "type": "tool_params",
                            "tool_name": event.get("tool_name"),
                            "tool_id": event.get("tool_id"),
                            "tool_params": event.get("tool_params", {})
                        }))
                    elif event.get("type") == "message_stop":
                        await websocket.send_text(json.dumps({
                            "type": "message_stop",
                            "data": event.get("data")
                        }))
                
                # Send completion message
                await websocket.send_text(json.dumps({
                    "type": "stream_end"
                }))
                
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": "Invalid JSON format"
                }))
            except Exception as e:
                logger.error(f"Error processing WebSocket message: {e}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": f"Processing error: {str(e)}"
                }))
                
    except WebSocketDisconnect:
        logger.info("WebSocket connection closed")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")

@app.get("/mcp-tools")
async def list_mcp_tools():
    """List available MCP tools from all servers"""
    try:
        mcp_tools = strands_agent.get_available_mcp_tools()
        return {
            "mcp_tools": mcp_tools,
            "total_count": len(mcp_tools),
            "servers_checked": len(set(tool.get('server_name', 'unknown') for tool in mcp_tools))
        }
    except Exception as e:
        logger.error(f"Error listing MCP tools: {e}")
        raise HTTPException(status_code=500, detail=f"Error listing MCP tools: {str(e)}")

@app.post("/reinitialize-with-mcp")
async def reinitialize_with_mcp_servers(server_urls: list[str]):
    """Reinitialize the agent with specific MCP server URLs"""
    try:
        logger.info(f"Reinitializing agent with MCP servers: {server_urls}")
        await strands_agent._initialize_agent_with_http_mcp(server_urls)
        
        return {
            "status": "success",
            "message": f"Agent reinitialized with {len(server_urls)} MCP server URLs",
            "server_urls": server_urls
        }
    except Exception as e:
        logger.error(f"Error reinitializing with MCP servers: {e}")
        raise HTTPException(status_code=500, detail=f"Error reinitializing: {str(e)}")

@app.get("/sessions")
async def list_sessions():
    """List all active sessions"""
    try:
        sessions = strands_agent.list_sessions()
        return {
            "sessions": sessions,
            "total_count": len(sessions)
        }
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        raise HTTPException(status_code=500, detail=f"Error listing sessions: {str(e)}")

@app.post("/sessions/{session_id}/cleanup")
async def cleanup_session(session_id: str):
    """Manually cleanup a specific session"""
    try:
        if session_id in strands_agent.session_manager.sessions:
            session = strands_agent.session_manager.sessions.pop(session_id)
            session.cleanup()
            return {"status": "success", "message": f"Session {session_id} cleaned up"}
        else:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    except Exception as e:
        logger.error(f"Error cleaning up session {session_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Error cleaning up session: {str(e)}")

@app.get("/tools")
async def list_available_tools():
    """List available tools for the agent"""
    try:
        tools_info = []
        
        if strands_agent.agent and hasattr(strands_agent.agent, 'tool_registry'):
            tool_registry = strands_agent.agent.tool_registry
            
            # Get tools from the registry
            try:
                # Try registry attribute
                if hasattr(tool_registry, 'registry'):
                    registry = tool_registry.registry
                    if isinstance(registry, dict):
                        for tool_name, tool_obj in registry.items():
                            tools_info.append({
                                "name": tool_name,
                                "description": getattr(tool_obj, 'description', getattr(tool_obj, '__doc__', 'No description available')),
                                "type": "registry_tool"
                            })
                
                # Try get_all_tool_specs method
                if hasattr(tool_registry, 'get_all_tool_specs'):
                    tool_specs = tool_registry.get_all_tool_specs()
                    if isinstance(tool_specs, dict):
                        for tool_name, spec in tool_specs.items():
                            # Avoid duplicates
                            if not any(tool['name'] == tool_name for tool in tools_info):
                                tools_info.append({
                                    "name": tool_name,
                                    "description": spec.get('description', 'No description available'),
                                    "type": "tool_spec"
                                })
                
            except Exception as e:
                logger.error(f"Error accessing tool registry: {e}")
        
        # Also try to get tools from the agent's tool_names property
        if strands_agent.agent and hasattr(strands_agent.agent, 'tool_names'):
            tool_names = strands_agent.agent.tool_names
            if tool_names:
                for name in tool_names:
                    # Avoid duplicates
                    if not any(tool['name'] == name for tool in tools_info):
                        tools_info.append({
                            "name": name,
                            "description": "Tool available in agent",
                            "type": "agent_tool"
                        })
        
        if tools_info:
            return {
                "tools": tools_info,
                "total_count": len(tools_info)
            }
        else:
            return {
                "tools": [],
                "message": "No tools found in registry"
            }
    except Exception as e:
        logger.error(f"Error listing tools: {e}")
        raise HTTPException(status_code=500, detail=f"Error listing tools: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
