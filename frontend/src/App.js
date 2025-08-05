import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { 
  Bot, 
  MessageCircle, 
  Send, 
  Trash2, 
  RefreshCw, 
  Circle, 
  Wrench, 
  Activity,
  Clock,
  CheckCircle,
  AlertCircle,
  Loader,
  ChevronDown,
  ChevronUp,
  Settings,
  ArrowRight
} from 'lucide-react';
import config from './config';
import MarkdownRenderer from './MarkdownRenderer';
import './App.css';

function App() {
  const [messages, setMessages] = useState([]);
  const [events, setEvents] = useState([]);
  const [tools, setTools] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState('connecting');
  const [toolsCount, setToolsCount] = useState(0);
  const [showTools, setShowTools] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const messagesEndRef = useRef(null);
  const eventsEndRef = useRef(null);
  const wsRef = useRef(null);

  // Scroll to bottom of messages
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  // Scroll to bottom of events
  const scrollEventsToBottom = () => {
    eventsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    scrollEventsToBottom();
  }, [events]);

  // Check health and load tools on component mount
  useEffect(() => {
    checkHealth();
    loadTools();
  }, []);

  // Cleanup WebSocket on component unmount
  useEffect(() => {
    return () => {
      if (wsRef.current && wsRef.current.readyState !== WebSocket.CLOSED) {
        console.log('🧹 Cleaning up WebSocket connection on unmount');
        wsRef.current.close();
      }
    };
  }, []);

  const checkHealth = async () => {
    try {
      const response = await axios.get('/health');
      const health = response.data;
      
      if (health.status === 'healthy' && health.agent_initialized) {
        setConnectionStatus('connected');
        setToolsCount(health.mcp_clients_count || 0);
      } else {
        setConnectionStatus('error');
      }
    } catch (error) {
      console.error('Health check failed:', error);
      setConnectionStatus('error');
    }
  };

  const loadTools = async () => {
    try {
      const response = await axios.get('/tools');
      setTools(response.data.tools || []);
    } catch (error) {
      console.error('Failed to load tools:', error);
    }
  };

  const addEvent = (type, message, details = null) => {
    const event = {
      id: Date.now() + Math.random(),
      type,
      message,
      details,
      timestamp: new Date().toLocaleTimeString()
    };
    setEvents(prev => [...prev, event]);
  };

  const handleSendMessage = async () => {
    console.log('🚀 handleSendMessage called', { inputValue, isStreaming });
    
    if (!inputValue.trim() || isStreaming) {
      console.log('❌ Message blocked:', { 
        emptyInput: !inputValue.trim(), 
        isStreaming 
      });
      return;
    }

    const userMessage = {
      id: Date.now(),
      type: 'user',
      content: inputValue,
      timestamp: new Date().toLocaleTimeString()
    };

    console.log('📝 Adding user message:', userMessage);
    setMessages(prev => [...prev, userMessage]);
    addEvent('user_message', `User: ${inputValue}`);
    
    const query = inputValue;
    setInputValue('');
    setIsStreaming(true);

    // Add assistant message placeholder
    const assistantMessage = {
      id: Date.now() + 1,
      type: 'assistant',
      content: '',
      timestamp: new Date().toLocaleTimeString(),
      isStreaming: true
    };
    
    console.log('🤖 Adding assistant message placeholder:', assistantMessage);
    setMessages(prev => [...prev, assistantMessage]);

    try {
      // Use WebSocket for real-time streaming
      console.log('📡 Starting WebSocket streaming request');
      addEvent('system', 'Starting WebSocket streaming request');
      
      // Create WebSocket connection to FastAPI backend
      const wsUrl = `${config.WS_BASE_URL}/ws`;
      const ws = new WebSocket(wsUrl);
      console.log('🔌 Connecting to WebSocket:', wsUrl);
      
      let assistantContent = '';

      ws.onopen = () => {
        console.log('🔌 WebSocket connected');
        addEvent('system', 'WebSocket connected');
        
        // Send the query with session ID if available
        const message = {
          query: query,
          ...(sessionId && { session_id: sessionId })
        };
        ws.send(JSON.stringify(message));
        console.log('📤 Sent query:', message);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          console.log('📦 Received WebSocket event:', data);

          if (data.type === 'session_created') {
            // Store the session ID for future requests
            setSessionId(data.session_id);
            addEvent('system', `Session created: ${data.session_id.substring(0, 8)}...`);
          } else if (data.type === 'text_chunk') {
            // Append text to assistant message in real-time
            assistantContent += data.content;
            setMessages(prev => prev.map(msg => 
              msg.id === assistantMessage.id 
                ? { ...msg, content: assistantContent }
                : msg
            ));
          } else if (data.type === 'tool_use') {
            // Add single newline before tool use for better readability
            assistantContent += '\n';
            setMessages(prev => prev.map(msg => 
              msg.id === assistantMessage.id 
                ? { ...msg, content: assistantContent }
                : msg
            ));
            
            // Display tool use event without parameters initially
            addEvent('tool_call', `Using tool: ${data.tool_name}`, {
              tool_name: data.tool_name,
              tool_id: data.tool_id,
              tool_params: {},
              has_params: false,
              pending_params: true
            });
          } else if (data.type === 'tool_params') {
            // Update the existing tool event with parameters
            setEvents(prev => prev.map(event => {
              if (event.details && event.details.tool_id === data.tool_id) {
                return {
                  ...event,
                  message: `Using tool: ${data.tool_name} with parameters`,
                  details: {
                    ...event.details,
                    tool_params: data.tool_params,
                    has_params: true,
                    pending_params: false
                  }
                };
              }
              return event;
            }));
          } else if (data.type === 'message_stop') {
            // Don't show individual message stops, they happen during tool use
            // Only log for debugging
            console.log('📋 Message stop event:', data.data);
          } else if (data.type === 'stream_end') {
            // Stream completed - this is the final event
            addEvent('system', 'Assistant response completed');
            
            // Mark assistant message as no longer streaming
            setMessages(prev => prev.map(msg => 
              msg.id === assistantMessage.id 
                ? { ...msg, isStreaming: false }
                : msg
            ));
            setIsStreaming(false);
            
            // Don't manually close - let the backend close first
          } else if (data.type === 'error') {
            // Handle stream error
            addEvent('error', `Stream error: ${data.message}`);
            ws.close();
            
            setMessages(prev => prev.map(msg => 
              msg.id === assistantMessage.id 
                ? { ...msg, content: `Error: ${data.message}`, isError: true, isStreaming: false }
                : msg
            ));
            setIsStreaming(false);
          }
        } catch (parseError) {
          console.error('Error parsing WebSocket event:', parseError, 'Raw data:', event.data);
        }
      };

      ws.onerror = (error) => {
        console.error('❌ WebSocket error:', error);
        addEvent('error', 'WebSocket connection error');
        
        setMessages(prev => prev.map(msg => 
          msg.id === assistantMessage.id 
            ? { ...msg, content: 'Error: WebSocket connection failed', isError: true, isStreaming: false }
            : msg
        ));
        setIsStreaming(false);
      };

      ws.onclose = (event) => {
        console.log('🔌 WebSocket closed:', event.code, event.reason);
        // Only show error for abnormal closures, but not after stream_end
        if (event.code !== 1000 && event.code !== 1001 && !event.wasClean) {
          // Only show error if we haven't already processed stream completion
          if (isStreaming) {
            addEvent('error', `WebSocket closed unexpectedly: ${event.reason || 'Connection lost'}`);
          }
        }
        setIsStreaming(false);
      };

    } catch (error) {
      console.error('❌ WebSocket creation error:', error);
      addEvent('error', `Error: ${error.message}`);
      
      setMessages(prev => prev.map(msg => 
        msg.id === assistantMessage.id 
          ? { ...msg, content: `Error: ${error.message}`, isError: true, isStreaming: false }
          : msg
      ));
      setIsStreaming(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const clearMessages = () => {
    setMessages([]);
    addEvent('system', 'Chat cleared');
  };

  const clearEvents = () => {
    setEvents([]);
  };

  const toggleTools = () => {
    setShowTools(!showTools);
  };

  const getStatusIcon = () => {
    switch (connectionStatus) {
      case 'connected':
        return <Circle className="w-3 h-3 text-green-500 fill-current" />;
      case 'connecting':
        return <Circle className="w-3 h-3 text-yellow-500 fill-current animate-pulse" />;
      case 'error':
        return <Circle className="w-3 h-3 text-red-500 fill-current" />;
      default:
        return <Circle className="w-3 h-3 text-gray-500 fill-current" />;
    }
  };

  const getStatusText = () => {
    switch (connectionStatus) {
      case 'connected':
        return 'Connected (WebSocket)';
      case 'connecting':
        return 'Connecting...';
      case 'error':
        return 'Connection Error';
      default:
        return 'Unknown';
    }
  };

  const getEventIcon = (type, details = null) => {
    switch (type) {
      case 'tool_call':
        return <Wrench className="w-4 h-4 text-blue-500" />;
      case 'user_message':
        return <MessageCircle className="w-4 h-4 text-green-500" />;
      case 'system':
        return <Activity className="w-4 h-4 text-gray-500" />;
      case 'error':
        return <AlertCircle className="w-4 h-4 text-red-500" />;
      default:
        return <Circle className="w-4 h-4 text-gray-400" />;
    }
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-left">
          <div className="header-title">
            <Bot className="w-8 h-8 text-blue-600" />
            <div>
              <h1>Strands Agent</h1>
              <span className="subtitle">with MCP & Redshift Integration</span>
            </div>
          </div>
        </div>
        <div className="header-right">
          <div className="status-indicator">
            {getStatusIcon()}
            <span>{getStatusText()}</span>
          </div>
          <div className="tools-count">
            <Wrench className="w-4 h-4" />
            <span>{tools.length} tools</span>
          </div>
          {sessionId && (
            <div className="session-info" style={{
              fontSize: '0.8rem',
              color: '#666',
              display: 'flex',
              alignItems: 'center',
              gap: '0.25rem'
            }}>
              <Circle className="w-3 h-3" />
              <span>Session: {sessionId.substring(0, 8)}...</span>
            </div>
          )}
        </div>
      </header>

      {/* Main Content */}
      <div className="main-content">
        {/* Chat Section */}
        <div className="chat-section">
          <div className="chat-header">
            <div className="chat-title">
              <MessageCircle className="w-5 h-5" />
              <h2>Chat</h2>
            </div>
            <div className="chat-header-buttons">
              <button onClick={toggleTools} className="tools-button">
                <Wrench className="w-4 h-4" />
                Tools ({tools.length})
                {showTools ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </button>
              <button onClick={clearMessages} className="clear-button">
                <Trash2 className="w-4 h-4" />
                Clear
              </button>
            </div>
          </div>

          {/* Tools Panel - Show/Hide based on state */}
          {showTools && (
            <div className="tools-dropdown">
              <div className="tools-dropdown-header">
                <h3>Available Tools</h3>
                <button onClick={loadTools} className="refresh-button">
                  <RefreshCw className="w-4 h-4" />
                </button>
              </div>
              <div className="tools-dropdown-content">
                {tools.length === 0 ? (
                  <div className="no-tools">
                    <Wrench className="w-6 h-6 text-gray-400 mb-2" />
                    <p>Loading tools...</p>
                  </div>
                ) : (
                  <div className="tools-grid">
                    {tools.map((tool, index) => (
                      <div key={index} className="tool-item">
                        <div className="tool-name">{tool.name}</div>
                        <div className="tool-type">{tool.type}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          <div className="chat-messages">
            {messages.length === 0 ? (
              <div className="welcome-message">
                <Bot className="w-12 h-12 text-blue-500 mb-4" />
                <h3>Welcome to Strands Agent!</h3>
                <p>I can help you with calculations, time queries, weather simulations, data generation, and more. In the future, I'll also be able to query your Redshift data warehouse.</p>
                <div className="example-queries">
                  <strong>Try asking:</strong>
                  <ul>
                    <li>"Generate 5 random passwords"</li>
                    <li>"Get weather forecast for Tokyo for 3 days"</li>
                    <li>"Calculate the derivative of x^2 + 3x + 1"</li>
                    <li>"What's the current time in London?"</li>
                  </ul>
                </div>
              </div>
            ) : (
              messages.map((message) => (
                <div key={message.id} className={`message ${message.type}`}>
                  <div className="message-header">
                    <span className="message-sender">
                      {message.type === 'user' ? 'You' : 'Assistant'}
                    </span>
                    <span className="message-time">{message.timestamp}</span>
                  </div>
                  <div className={`message-content ${message.isError ? 'error' : ''}`}>
                    {message.type === 'assistant' ? (
                      <MarkdownRenderer content={message.content} />
                    ) : (
                      message.content
                    )}
                  </div>
                </div>
              ))
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="chat-input">
            <div className="input-wrapper">
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Ask me anything..."
                disabled={isStreaming}
                className="chat-input-field"
              />
              <button
                onClick={handleSendMessage}
                disabled={!inputValue.trim() || isStreaming}
                className="send-button"
              >
                {isStreaming ? (
                  <span className="interactive-spinner">
                    <Loader className="w-4 h-4 animate-spin" />
                  </span>
                ) : (
                  <Send className="w-4 h-4" />
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Events Section */}
        <div className="events-section">
          <div className="events-header">
            <div className="events-title">
              <Activity className="w-5 h-5" />
              <h2>Events</h2>
            </div>
            <button onClick={clearEvents} className="clear-button">
              <Trash2 className="w-4 h-4" />
              Clear
            </button>
          </div>

          <div className="events-content">
            {events.length === 0 ? (
              <div className="no-events">
                <Activity className="w-8 h-8 text-gray-400 mb-2" />
                <p>Events will appear here as you interact with the agent</p>
              </div>
            ) : (
              events.map((event) => (
                <div key={event.id} className={`event ${event.type}`}>
                  <div className="event-icon">
                    {getEventIcon(event.type, event.details)}
                  </div>
                  <div className="event-content">
                    <div className="event-message">{event.message}</div>
                    <div className="event-time">
                      <Clock className="w-3 h-3" />
                      {event.timestamp}
                    </div>
                    {event.details && (
                      <div className="event-details">
                        {/* Display tool parameters if available */}
                        {event.details.has_params && (
                          <div className="tool-params">
                            <strong>Parameters:</strong>
                            <pre style={{
                              whiteSpace: 'pre-wrap',
                              wordBreak: 'break-word',
                              overflowWrap: 'break-word',
                              fontSize: '0.8rem',
                              maxWidth: '100%',
                              overflow: 'hidden'
                            }}>
                              {JSON.stringify(event.details.tool_params, null, 2)}
                            </pre>
                          </div>
                        )}
                        {/* Show pending state */}
                        {event.details.pending_params && (
                          <div className="tool-params-pending" style={{
                            fontStyle: 'italic',
                            color: '#666'
                          }}>
                            Loading parameters...
                          </div>
                        )}
                        {/* Show basic details if no special formatting and no params */}
                        {!event.details.has_params && !event.details.pending_params && (
                          <pre style={{
                            whiteSpace: 'pre-wrap',
                            wordBreak: 'break-word',
                            fontSize: '0.8rem'
                          }}>
                            {JSON.stringify(event.details, null, 2)}
                          </pre>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
            <div ref={eventsEndRef} />
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
