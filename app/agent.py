import asyncio
import logging
import uuid
import time
from typing import AsyncGenerator, Dict, Any, List
from strands import Agent
from strands_tools import calculator, current_time
from mcp_utils import create_mcp_clients, MCPClientContext, get_all_available_tools

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger(__name__)

class SessionAgent:
    """Individual agent instance for a specific session"""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.agent = None
        self.mcp_clients = []
        self.mcp_context = None
        self.created_at = time.time()
        self.last_accessed = time.time()
        self._processed_tools = set()
        self._sent_tool_params = set()
        # Don't initialize agent in __init__ - will be done async
        self._initialized = False
    
    async def _initialize_agent(self):
        """Initialize the agent with tools asynchronously"""
        if self._initialized:
            return
            
        try:
            # Define MCP server URLs to try
            mcp_server_urls = [
                "http://localhost:8092/mcp",  # Sample MCP server
                # Add more MCP server URLs here as needed
            ]
            
            # Try to connect to MCP servers
            mcp_tools = []
            if mcp_server_urls:
                try:
                    logger.info(f"Session {self.session_id}: Attempting to connect to {len(mcp_server_urls)} MCP servers")
                    
                    # Now we can await this since we're in an async context
                    self.mcp_clients, mcp_tools = await create_mcp_clients(mcp_server_urls)
                    logger.info(f"Session {self.session_id}: Connected to {len(self.mcp_clients)} MCP servers, found {len(mcp_tools)} tools")
                    
                except Exception as e:
                    logger.error(f"Session {self.session_id}: Failed to connect to MCP servers: {e}")
                    logger.info(f"Session {self.session_id}: Continuing with built-in tools only")
            
            # Create agent with tools
            self.agent = Agent(
                model="us.anthropic.claude-3-7-sonnet-20250219-v1:0",
                tools=mcp_tools,
                system_prompt=f"""You are a helpful AI assistant with access to various tools. Session ID: {self.session_id}

You can help users with:
- Mathematical calculations and expressions
- Getting current time information
- General questions and assistance

When MCP servers are available, you'll also have access to additional tools for:
- File operations
- Web requests
- Data processing
- And other specialized tasks

Always explain what you're doing when using tools, and be helpful and informative in your responses.""",
                callback_handler=None  # Disable default callback for streaming
            )
            
            logger.info(f"Session {self.session_id}: Agent initialized successfully with {len(mcp_tools)} tools")
            self._initialized = True
                
        except Exception as e:
            logger.error(f"Session {self.session_id}: Failed to initialize agent: {e}")
            # Fallback to basic agent
            self.agent = Agent(
                model="us.anthropic.claude-3-7-sonnet-20250219-v1:0",
                tools=[calculator, current_time],
                system_prompt=f"You are a helpful AI assistant with mathematical and time tools available. Session ID: {self.session_id}",
                callback_handler=None
            )
            self._initialized = True
    
    def update_last_accessed(self):
        """Update the last accessed timestamp"""
        self.last_accessed = time.time()

    async def stream_response(self, query: str) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream agent response asynchronously for this session"""
        try:
            # Ensure agent is initialized before use
            if not self._initialized:
                await self._initialize_agent()
            
            if not self.agent:
                yield {"error": "Agent not initialized"}
                return
            
            # If we have MCP clients, use them in context
            if self.mcp_clients:
                # Create a new context manager for each request
                mcp_context = MCPClientContext(self.mcp_clients)
                with mcp_context:
                    # Get async iterator for agent response
                    agent_stream = self.agent.stream_async(query)
                    
                    # Process events as they arrive
                    async for event in agent_stream:
                        processed_event = self._process_stream_event(event)
                        if processed_event:  # Only yield non-None events
                            yield processed_event
            else:
                # No MCP context needed, use agent directly
                agent_stream = self.agent.stream_async(query)
                
                # Process events as they arrive
                async for event in agent_stream:
                    processed_event = self._process_stream_event(event)
                    if processed_event:  # Only yield non-None events
                        yield processed_event
                    
        except Exception as e:
            logger.error(f"Session {self.session_id}: Error in stream_response: {e}")
            yield {
                "type": "error",
                "data": f"Error: {str(e)}"
            }

    def _process_stream_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """Process a single stream event using only nested structure"""
        # Only process nested event structure, ignore legacy format completely
        if "event" in event:
            nested_event = event["event"]
            
            if "contentBlockDelta" in nested_event:
                delta = nested_event["contentBlockDelta"]["delta"]
                if "text" in delta:
                    return {
                        "type": "text",
                        "data": delta["text"]
                    }
            elif "contentBlockStart" in nested_event:
                start = nested_event["contentBlockStart"]["start"]
                if "toolUse" in start:
                    tool_use = start["toolUse"]
                    tool_id = tool_use.get("toolUseId")
                    
                    # Only emit tool_use event once per tool, but without parameters yet
                    if tool_id not in self._processed_tools:
                        self._processed_tools.add(tool_id)
                        return {
                            "type": "tool_use",
                            "tool_name": tool_use.get("name"),
                            "tool_id": tool_id,
                            "tool_params": {},  # Parameters come later
                            "data": f"Using tool: {tool_use.get('name')}"
                        }
            elif "messageStop" in nested_event:
                return {
                    "type": "message_stop",
                    "data": f"Message stopped: {nested_event['messageStop'].get('stopReason', 'unknown')}"
                }
        
        # Check if we can find complete tool parameters in the messages array
        # This happens after the tool has been called but before results come back
        if ("messages" in event and isinstance(event["messages"], list)):
            
            for msg in reversed(event["messages"]):
                if msg.get("role") == "assistant" and "content" in msg:
                    for content in msg["content"]:
                        if "toolUse" in content:
                            tool_use = content["toolUse"]
                            tool_id = tool_use.get("toolUseId")
                            tool_params = tool_use.get("input", {})
                            
                            # If we have parameters and haven't sent them yet
                            if (tool_params and 
                                tool_id in self._processed_tools and 
                                tool_id not in self._sent_tool_params):
                                
                                self._sent_tool_params.add(tool_id)
                                return {
                                    "type": "tool_params",
                                    "tool_name": tool_use.get("name"),
                                    "tool_id": tool_id,
                                    "tool_params": tool_params,
                                    "data": f"Tool parameters for {tool_use.get('name')}"
                                }
        
        # Ignore all other event types
        return None

    def cleanup(self):
        """Clean up session resources"""
        try:
            if self.mcp_context:
                logger.info(f"Session {self.session_id}: MCP context cleanup completed")
            if self.mcp_clients:
                logger.info(f"Session {self.session_id}: Cleaned up {len(self.mcp_clients)} MCP clients")
        except Exception as e:
            logger.error(f"Session {self.session_id}: Error during cleanup: {e}")

class SessionManager:
    """Manages multiple agent sessions"""
    
    def __init__(self, session_timeout: int = 3600):  # 1 hour default timeout
        self.sessions: Dict[str, SessionAgent] = {}
        self.session_timeout = session_timeout
    
    def create_session(self, session_id: str = None) -> str:
        """Create a new session and return the session ID"""
        if session_id is None:
            session_id = str(uuid.uuid4())
        
        if session_id in self.sessions:
            # Update existing session
            self.sessions[session_id].update_last_accessed()
        else:
            # Create new session (agent will be initialized lazily when first used)
            logger.info(f"Creating new session: {session_id}")
            self.sessions[session_id] = SessionAgent(session_id)
        
        return session_id
    
    def get_session(self, session_id: str) -> SessionAgent:
        """Get a session agent by ID"""
        if session_id not in self.sessions:
            # Create session if it doesn't exist
            self.create_session(session_id)
        
        session = self.sessions[session_id]
        session.update_last_accessed()
        return session
    
    def cleanup_expired_sessions(self):
        """Remove expired sessions"""
        current_time = time.time()
        expired_sessions = []
        
        for session_id, session in self.sessions.items():
            if current_time - session.last_accessed > self.session_timeout:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            logger.info(f"Cleaning up expired session: {session_id}")
            session = self.sessions.pop(session_id)
            session.cleanup()
    
    def list_sessions(self) -> List[Dict[str, Any]]:
        """List all active sessions"""
        return [
            {
                "session_id": session_id,
                "created_at": session.created_at,
                "last_accessed": session.last_accessed,
                "age_seconds": time.time() - session.created_at
            }
            for session_id, session in self.sessions.items()
        ]

class StrandsAgent:
    """Legacy wrapper that now uses SessionManager for backward compatibility"""
    
    def __init__(self):
        self.session_manager = SessionManager()
        # Create a default session for backward compatibility
        self.default_session_id = "default"
        self.session_manager.create_session(self.default_session_id)
        # Initialize the default session immediately for health checks
        self._init_default_session_task = None
    
    async def _ensure_default_session_initialized(self):
        """Ensure the default session is initialized"""
        if self._init_default_session_task is None:
            default_session = self.session_manager.get_session(self.default_session_id)
            if not default_session._initialized:
                self._init_default_session_task = asyncio.create_task(default_session._initialize_agent())
                await self._init_default_session_task

    @property
    def agent(self):
        """Get the default session's agent for backward compatibility"""
        return self.session_manager.get_session(self.default_session_id).agent
    
    @property 
    def mcp_clients(self):
        """Get the default session's MCP clients for backward compatibility"""
        return self.session_manager.get_session(self.default_session_id).mcp_clients
    
    def stream_response(self, query: str, session_id: str = None) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream agent response asynchronously with session support"""
        if session_id is None:
            session_id = self.default_session_id
        
        session = self.session_manager.get_session(session_id)
        return session.stream_response(query)
    
    def get_session_agent(self, session_id: str) -> SessionAgent:
        """Get a specific session agent"""
        return self.session_manager.get_session(session_id)
    
    def create_session(self, session_id: str = None) -> str:
        """Create a new session"""
        return self.session_manager.create_session(session_id)
    
    def list_sessions(self) -> List[Dict[str, Any]]:
        """List all active sessions"""
        return self.session_manager.list_sessions()
    
    def cleanup_expired_sessions(self):
        """Clean up expired sessions"""
        self.session_manager.cleanup_expired_sessions()
    
    def get_available_mcp_tools(self) -> List[Dict[str, Any]]:
        """Get information about available MCP tools"""
        try:
            return get_all_available_tools()
        except Exception as e:
            logger.error(f"Error getting MCP tools info: {e}")
            return []
    
    def cleanup(self):
        """Clean up all sessions and resources"""
        try:
            for session_id, session in self.session_manager.sessions.items():
                session.cleanup()
            self.session_manager.sessions.clear()
            logger.info("All sessions cleaned up")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

# Global agent instance
strands_agent = StrandsAgent()
