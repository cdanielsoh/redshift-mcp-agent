import React from 'react';
import { marked } from 'marked';

// Configure marked options for better rendering
marked.setOptions({
  breaks: false, // Disable automatic line breaks to reduce spacing
  gfm: true,     // Enable GitHub Flavored Markdown
  sanitize: false, // Allow HTML (be careful with this in production)
  smartLists: true,
  smartypants: true,
});

const MarkdownRenderer = ({ content, className = '' }) => {
  // Parse markdown to HTML
  const htmlContent = marked(content);

  return (
    <div 
      className={`markdown-content ${className}`}
      dangerouslySetInnerHTML={{ __html: htmlContent }}
      style={{
        // Basic markdown styling
        lineHeight: '1.6',
        color: 'inherit'
      }}
    />
  );
};

export default MarkdownRenderer;