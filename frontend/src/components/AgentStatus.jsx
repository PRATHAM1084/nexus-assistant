import React from "react";

export default function AgentStatus({ agents, statuses }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
      <h3 className="sidebar-title">System Agent Pool</h3>
      
      {agents.length === 0 ? (
        <div style={{ color: "var(--text-muted)", fontSize: "12px", fontStyle: "italic" }}>
          No agents loaded.
        </div>
      ) : (
        agents.map((agent) => {
          const status = statuses[agent.name] || "idle";
          
          return (
            <div key={agent.name} className="agent-card">
              <div className="agent-details">
                <div className="agent-name" style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                  {agent.name}
                  {agent.type === "dynamic" && (
                    <span 
                      style={{ 
                        fontSize: "8px", 
                        backgroundColor: "var(--color-primary-glow)", 
                        color: "var(--color-primary)",
                        padding: "1px 4px",
                        borderRadius: "3px",
                        border: "1px solid hsla(263, 85%, 65%, 0.3)"
                      }}
                    >
                      DYNAMIC
                    </span>
                  )}
                </div>
                <div className="agent-type">
                  {agent.tools.length} Tools Available
                </div>
              </div>
              
              <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                <span style={{ fontSize: "10px", color: "var(--text-muted)" }}>
                  {status.toUpperCase()}
                </span>
                <span className={`status-dot ${status}`} />
              </div>
            </div>
          );
        })
      )}
    </div>
  );
}
