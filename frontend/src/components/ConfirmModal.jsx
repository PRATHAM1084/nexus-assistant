import React, { useState } from "react";

export default function ConfirmModal({ isOpen, request, onRespond }) {
  if (!isOpen || !request) return null;

  const [notes, setNotes] = useState("");

  const handleApprove = () => {
    onRespond(request.token, true, notes);
    setNotes("");
  };

  const handleDeny = () => {
    onRespond(request.token, false, notes);
    setNotes("");
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content glass-panel">
        <div className="modal-header">
          <span>⚠️</span> SECURITY VERIFICATION REQUIRED
        </div>
        
        <div className="modal-body">
          <p>
            The agent is attempting a <strong>critical operation</strong> that requires your explicit administrative authorization:
          </p>
          
          <div style={{ display: "flex", justifyContent: "space-between", fontSize: "12px", borderBottom: "1px solid var(--bg-glass-border)", paddingBottom: "8px" }}>
            <span><strong>ACTION TYPE:</strong> {request.action_type.toUpperCase()}</span>
            <span style={{ color: "var(--color-accent-amber)" }}>PENDING APPROVAL</span>
          </div>

          <div>
            <strong>JUSTIFICATION:</strong>
            <div style={{ fontStyle: "italic", fontSize: "13px", marginTop: "4px", color: "var(--text-primary)" }}>
              "{request.justification}"
            </div>
          </div>

          <div>
            <strong>ACTION DETAILS:</strong>
            <div className="modal-code-box">
              {request.details}
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
            <strong>OPTIONAL CORRECTION NOTES / DENIAL REASON:</strong>
            <input
              type="text"
              placeholder="e.g. Do not touch that key, use HKCU instead..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              className="modal-input"
            />
          </div>
        </div>

        <div className="modal-footer">
          <button className="btn-secondary" onClick={handleDeny}>
            ❌ DENY ACTION
          </button>
          <button className="btn-primary" style={{ backgroundColor: "var(--color-accent-green)", color: "#000" }} onClick={handleApprove}>
            ✅ APPROVE ACTION
          </button>
        </div>
      </div>
    </div>
  );
}
