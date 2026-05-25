import React, { useState, useRef, useEffect } from "react";

// Simple custom Markdown-like parser to avoid dependency issues
function parseMarkdown(text) {
  if (!text) return "";
  
  let htmlText = text;
  
  // Escape HTML tags to prevent XSS
  htmlText = htmlText
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  // Code blocks (fenced with ```)
  htmlText = htmlText.replace(/```([\s\S]*?)```/g, (match, code) => {
    // Separate language from code if specified
    const lines = code.trim().split("\n");
    let lang = "code";
    let codeContent = code;
    if (lines.length > 0 && lines[0].length < 15 && !lines[0].includes(" ") && lines[0] !== "") {
      lang = lines[0];
      codeContent = lines.slice(1).join("\n");
    }
    return `<div class="code-block-wrapper">
      <div class="code-block-header">${lang.toUpperCase()}</div>
      <pre class="code-block-content"><code>${codeContent}</code></pre>
    </div>`;
  });

  // Inline code
  htmlText = htmlText.replace(/`([^`\n]+)`/g, '<code class="inline-code">$1</code>');

  // Bold
  htmlText = htmlText.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");

  // Bullet points
  htmlText = htmlText.replace(/^\s*-\s+(.+)$/gm, "<li>$1</li>");
  htmlText = htmlText.replace(/(<li>.*<\/li>)/gs, "<ul>$1</ul>");

  // Line breaks
  htmlText = htmlText.replace(/\n/g, "<br />");

  return htmlText;
}

export default function ChatInterface({ messages, onSendMessage, isWaiting }) {
  const [inputText, setInputText] = useState("");
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, isWaiting]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!inputText.trim() || isWaiting) return;
    onSendMessage(inputText.trim());
    setInputText("");
  };

  return (
    <div className="chat-container glass-panel">
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div style={{ 
            display: "flex", 
            flexDirection: "column", 
            alignItems: "center", 
            justifyContent: "center", 
            height: "100%", 
            color: "var(--text-secondary)", 
            gap: "12px",
            textAlign: "center",
            padding: "0 24px"
          }}>
            <span style={{ fontSize: "40px" }}>🛡️</span>
            <div style={{ fontSize: "18px", fontWeight: "600" }}>Welcome to NexusAgent Console</div>
            <div style={{ fontSize: "13px", color: "var(--text-muted)", maxWidth: "400px" }}>
              I have full administrative capability on this computer. Toggle between Gemini and local Ollama engines, set system guidelines, and ask me to automate tasks.
            </div>
          </div>
        ) : (
          messages.map((msg, index) => (
            <div key={index} className={`chat-bubble ${msg.role}`}>
              <div 
                dangerouslySetInnerHTML={{ __html: parseMarkdown(msg.content) }}
                className="markdown-body"
              />
            </div>
          ))
        )}
        
        {isWaiting && (
          <div className="chat-bubble assistant" style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <span className="logo-indicator" style={{ width: "8px", height: "8px" }} />
            <span style={{ color: "var(--text-secondary)", fontStyle: "italic", fontSize: "13px" }}>
              Nexus Core is executing tasks... (Check live console log below)
            </span>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={handleSubmit} className="chat-input-bar">
        <input
          type="text"
          placeholder={isWaiting ? "Core is busy processing..." : "Command NexusAgent (e.g. Write a script to audit open ports)..."}
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          disabled={isWaiting}
          className="chat-input"
        />
        <button type="submit" className="btn-primary" disabled={isWaiting || !inputText.trim()}>
          SEND COMMAND
        </button>
      </form>

      {/* Style overrides for markdown items inside chat */}
      <style>{`
        .markdown-body ul {
          margin-left: 20px;
          margin-bottom: 8px;
        }
        .markdown-body li {
          margin-bottom: 4px;
        }
        .code-block-wrapper {
          background: #0d1117;
          border: 1px solid var(--bg-glass-border);
          border-radius: 6px;
          margin: 10px 0;
          overflow: hidden;
        }
        .code-block-header {
          background: #161b22;
          color: var(--text-secondary);
          padding: 6px 12px;
          font-size: 10px;
          font-weight: 600;
          border-bottom: 1px solid var(--bg-glass-border);
        }
        .code-block-content {
          padding: 12px;
          font-family: var(--font-mono);
          font-size: 12px;
          overflow-x: auto;
          color: #e6edf3;
        }
        .inline-code {
          background: hsla(224, 20%, 30%, 0.35);
          color: var(--color-secondary);
          padding: 2px 5px;
          border-radius: 4px;
          font-family: var(--font-mono);
          font-size: 12px;
        }
      `}</style>
    </div>
  );
}
