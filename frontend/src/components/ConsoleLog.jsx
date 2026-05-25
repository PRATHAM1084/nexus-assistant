import React, { useEffect, useRef } from "react";

export default function ConsoleLog({ logs, onClear }) {
  const terminalEndRef = useRef(null);

  useEffect(() => {
    // Auto-scroll to bottom of logs on update
    if (terminalEndRef.current) {
      terminalEndRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [logs]);

  return (
    <div className="console-container glass-panel">
      <div className="console-header">
        <span>🤖 NEXUS CORE LIVE ACTIVITY MONITOR</span>
        <button 
          onClick={onClear} 
          style={{
            background: "transparent",
            border: "1px solid var(--bg-glass-border)",
            color: "var(--text-secondary)",
            padding: "2px 8px",
            borderRadius: "4px",
            fontSize: "10px",
            cursor: "pointer"
          }}
        >
          CLEAR LOGS
        </button>
      </div>
      <div className="console-terminal">
        {logs.length === 0 ? (
          <div style={{ color: "var(--text-muted)", fontStyle: "italic" }}>
            Ready. Waiting for agent operations...
          </div>
        ) : (
          logs.map((log, index) => (
            <div key={index} className={`log-line ${log.stream}`}>
              {log.stream === "stdout" && <span style={{ color: "var(--color-secondary)", marginRight: "6px" }}>&gt;</span>}
              {log.stream === "stderr" && <span style={{ color: "var(--color-accent-red)", marginRight: "6px" }}>[ERR]</span>}
              {log.stream === "info" && <span style={{ color: "var(--color-primary)", marginRight: "6px" }}>[SYS]</span>}
              {log.message}
            </div>
          ))
        )}
        <div ref={terminalEndRef} />
      </div>
    </div>
  );
}
