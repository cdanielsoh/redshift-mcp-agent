// Configuration for different environments

const config = {
  // API base URL - will use proxy in development
  API_BASE_URL: (() => {
    if (process.env.REACT_APP_API_URL) {
      return process.env.REACT_APP_API_URL;
    }
    
    // If accessing via localhost, use proxy (empty string)
    const host = window.location.hostname;
    if (host === 'localhost' || host === '127.0.0.1') {
      return '';
    }
    
    // For remote access, explicitly set the API URL
    const protocol = window.location.protocol;
    const port = '8000';
    return `${protocol}//${host}:${port}`;
  })(),
  
  // WebSocket URL - adjust based on environment
  WS_BASE_URL: (() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.hostname;
    const port = process.env.REACT_APP_WS_PORT || '8000';
    
    // If accessing via localhost (SSH tunnel), use localhost for WebSocket too
    if (host === 'localhost' || host === '127.0.0.1') {
      return `${protocol}//${host}:${port}`;
    }
    
    // For direct EC2 access, use the same host
    return `${protocol}//${host}:${port}`;
  })(),
  
  // Environment detection
  isDevelopment: process.env.NODE_ENV === 'development',
  isProduction: process.env.NODE_ENV === 'production',
};

export default config;
