import React, { useState, useEffect } from "react";

export default function SettingsPanel({ 
  configData, 
  onSaveConfig, 
  memoryData, 
  onSaveMemory,
  systemStats,
  onSimulateAction
}) {
  const [provider, setProvider] = useState("gemini_cli");
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [ollamaHost, setOllamaHost] = useState("http://localhost:11434");
  const [approvalMode, setApprovalMode] = useState("standard");
  const [activeTab, setActiveTab] = useState("engine"); // "engine", "memory", "prompts", "simulator"
  
  const [ollamaModels, setOllamaModels] = useState([]);
  
  // Memory inputs
  const [newRule, setNewRule] = useState("");
  const [rules, setRules] = useState([]);
  const [newPath, setNewPath] = useState("");
  const [doNotTouch, setDoNotTouch] = useState([]);

  // Prompts Editor
  const [availableAgents, setAvailableAgents] = useState([]);
  const [selectedAgent, setSelectedAgent] = useState("");
  const [systemPromptText, setSystemPromptText] = useState("");

  useEffect(() => {
    if (configData) {
      setProvider(configData.provider || "gemini_cli");
      setApprovalMode(configData.approval_mode || "standard");
      setOllamaHost(configData.ollama_host || "http://localhost:11434");
      
      if (configData.provider === "ollama") {
        setModel(configData.ollama_model || "llama3");
      } else {
        setModel(configData.gemini_model || "gemini-1.5-flash");
      }
    }
  }, [configData]);

  useEffect(() => {
    if (memoryData) {
      setRules(memoryData.rules || []);
      setDoNotTouch(memoryData.do_not_touch || []);
    }
  }, [memoryData]);

  useEffect(() => {
    if (provider === "ollama") {
      fetchOllamaModels();
    }
  }, [provider, ollamaHost]);

  // Load static prompts list
  useEffect(() => {
    fetchAgentPrompts();
  }, []);

  const fetchOllamaModels = async () => {
    try {
      const res = await fetch("http://localhost:8000/api/ollama/models");
      const data = await res.json();
      if (data.status === "success" || data.status === "offline") {
        setOllamaModels(data.models);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const fetchAgentPrompts = async () => {
    try {
      const res = await fetch("http://localhost:8000/api/agents/prompts");
      const promptsData = await res.json();
      const agentsList = Object.keys(promptsData);
      setAvailableAgents(agentsList);
      if (agentsList.length > 0) {
        setSelectedAgent(agentsList[0]);
        setSystemPromptText(promptsData[agentsList[0]]);
      }
    } catch (e) {
      console.error("Failed to load agent prompts:", e);
    }
  };

  const handleAgentChange = async (agentName) => {
    setSelectedAgent(agentName);
    try {
      const res = await fetch("http://localhost:8000/api/agents/prompts");
      const promptsData = await res.json();
      setSystemPromptText(promptsData[agentName] || "");
    } catch (e) {
      console.error(e);
    }
  };

  const handleSavePrompt = async () => {
    try {
      const res = await fetch("http://localhost:8000/api/agents/prompts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ agent_name: selectedAgent, system_prompt: systemPromptText })
      });
      const data = await res.json();
      if (data.status === "success") {
        alert(`Prompt updated successfully for ${selectedAgent}.`);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleSaveSettings = () => {
    onSaveConfig({
      provider,
      model,
      api_key: apiKey,
      ollama_host: ollamaHost,
      approval_mode: approvalMode
    });
  };

  const handleAddRule = () => {
    if (!newRule.trim()) return;
    const updated = [...rules, newRule.trim()];
    setRules(updated);
    onSaveMemory(updated, doNotTouch);
    setNewRule("");
  };

  const handleRemoveRule = (index) => {
    const updated = rules.filter((_, i) => i !== index);
    setRules(updated);
    onSaveMemory(updated, doNotTouch);
  };

  const handleAddPath = () => {
    if (!newPath.trim()) return;
    const updated = [...doNotTouch, newPath.trim()];
    setDoNotTouch(updated);
    onSaveMemory(rules, updated);
    setNewPath("");
  };

  const handleRemovePath = (index) => {
    const updated = doNotTouch.filter((_, i) => i !== index);
    setDoNotTouch(updated);
    onSaveMemory(rules, updated);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px", height: "100%", overflowY: "hidden" }}>
      
      {/* 1. Real-time System stats header widget */}
      <div style={{ background: "hsla(224, 25%, 5%, 0.45)", border: "1px solid var(--bg-glass-border)", borderRadius: "8px", padding: "12px", display: "flex", flexDirection: "column", gap: "10px" }}>
        <div style={{ fontSize: "11px", fontWeight: "800", color: "var(--text-secondary)", letterSpacing: "1px" }}>SYSTEM METRICS HUD</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "8px", textAlign: "center" }}>
          
          <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <span style={{ fontSize: "10px", color: "var(--text-muted)" }}>CPU</span>
            <span style={{ fontSize: "14px", fontWeight: "800", color: "var(--color-secondary)" }}>{systemStats.cpu.toFixed(0)}%</span>
            <div style={{ width: "100%", height: "3px", background: "var(--bg-glass-border)", borderRadius: "2px", overflow: "hidden" }}>
              <div style={{ width: `${systemStats.cpu}%`, height: "100%", background: "var(--color-secondary)", transition: "width 0.5s ease" }} />
            </div>
          </div>
          
          <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <span style={{ fontSize: "10px", color: "var(--text-muted)" }}>RAM</span>
            <span style={{ fontSize: "14px", fontWeight: "800", color: "var(--color-primary)" }}>{systemStats.ram.toFixed(0)}%</span>
            <div style={{ width: "100%", height: "3px", background: "var(--bg-glass-border)", borderRadius: "2px", overflow: "hidden" }}>
              <div style={{ width: `${systemStats.ram}%`, height: "100%", background: "var(--color-primary)", transition: "width 0.5s ease" }} />
            </div>
          </div>
          
          <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
            <span style={{ fontSize: "10px", color: "var(--text-muted)" }}>DISK C:</span>
            <span style={{ fontSize: "14px", fontWeight: "800", color: "var(--color-accent-blue)" }}>{systemStats.disk.toFixed(0)}%</span>
            <div style={{ width: "100%", height: "3px", background: "var(--bg-glass-border)", borderRadius: "2px", overflow: "hidden" }}>
              <div style={{ width: `${systemStats.disk}%`, height: "100%", background: "var(--color-accent-blue)", transition: "width 0.5s ease" }} />
            </div>
          </div>

        </div>
      </div>

      {/* Tabs list */}
      <div style={{ display: "flex", borderBottom: "1px solid var(--bg-glass-border)", fontSize: "11px", fontWeight: "600", color: "var(--text-secondary)" }}>
        <button onClick={() => setActiveTab("engine")} style={{ flex: 1, background: "none", border: "none", borderBottom: activeTab === "engine" ? "2px solid var(--color-secondary)" : "none", color: activeTab === "engine" ? "var(--color-secondary)" : "var(--text-muted)", padding: "6px 0", cursor: "pointer" }}>ENGINE</button>
        <button onClick={() => setActiveTab("memory")} style={{ flex: 1, background: "none", border: "none", borderBottom: activeTab === "memory" ? "2px solid var(--color-secondary)" : "none", color: activeTab === "memory" ? "var(--color-secondary)" : "var(--text-muted)", padding: "6px 0", cursor: "pointer" }}>MEMORY</button>
        <button onClick={() => setActiveTab("prompts")} style={{ flex: 1, background: "none", border: "none", borderBottom: activeTab === "prompts" ? "2px solid var(--color-secondary)" : "none", color: activeTab === "prompts" ? "var(--color-secondary)" : "var(--text-muted)", padding: "6px 0", cursor: "pointer" }}>PROMPTS</button>
        <button onClick={() => setActiveTab("simulator")} style={{ flex: 1, background: "none", border: "none", borderBottom: activeTab === "simulator" ? "2px solid var(--color-secondary)" : "none", color: activeTab === "simulator" ? "var(--color-secondary)" : "var(--text-muted)", padding: "6px 0", cursor: "pointer" }}>SIMULATE</button>
      </div>

      {/* Tab Panels */}
      <div style={{ flexGrow: 1, overflowY: "auto", paddingRight: "4px" }}>
        
        {/* Engine settings tab */}
        {activeTab === "engine" && (
          <div>
            <div className="settings-group">
              <label className="settings-label">Model Provider</label>
              <select 
                className="settings-select" 
                value={provider} 
                onChange={(e) => {
                  setProvider(e.target.value);
                  setModel(e.target.value === "ollama" ? "llama3" : "gemini-1.5-flash");
                }}
              >
                <option value="gemini_cli">Gemini CLI (Local Wrapper)</option>
                <option value="gemini_api">Gemini Developer API</option>
                <option value="ollama">Ollama (Local Offline)</option>
              </select>
            </div>

            <div className="settings-group">
              <label className="settings-label">Model Identifier</label>
              {provider === "ollama" ? (
                <select className="settings-select" value={model} onChange={(e) => setModel(e.target.value)}>
                  {ollamaModels.length === 0 ? <option value="llama3">llama3</option> : ollamaModels.map(m => <option key={m} value={m}>{m}</option>)}
                </select>
              ) : (
                <input 
                  type="text" 
                  className="settings-input" 
                  value={model} 
                  onChange={(e) => setModel(e.target.value)} 
                  placeholder="e.g. gemini-1.5-flash"
                />
              )}
            </div>

            {provider === "gemini_api" && (
              <div className="settings-group">
                <label className="settings-label">Gemini API Key</label>
                <input 
                  type="password" 
                  className="settings-input" 
                  value={apiKey} 
                  onChange={(e) => setApiKey(e.target.value)} 
                  placeholder={configData?.has_api_key ? "••••••••••••••••" : "Enter API Key"}
                />
              </div>
            )}

            {provider === "ollama" && (
              <div className="settings-group">
                <label className="settings-label">Ollama Port Host</label>
                <input 
                  type="text" 
                  className="settings-input" 
                  value={ollamaHost} 
                  onChange={(e) => setOllamaHost(e.target.value)} 
                  placeholder="http://localhost:11434"
                />
              </div>
            )}

            <div className="settings-group">
              <label className="settings-label">Safety Mode</label>
              <select className="settings-select" value={approvalMode} onChange={(e) => setApprovalMode(e.target.value)}>
                <option value="strict">Strict (Approve all operations)</option>
                <option value="standard">Standard (Approve system changes)</option>
                <option value="yolo">YOLO (Autonomous mode)</option>
              </select>
            </div>

            <button className="btn-primary" style={{ width: "100%", padding: "10px 0", marginTop: "8px" }} onClick={handleSaveSettings}>
              SAVE CONFIGURATIONS
            </button>
          </div>
        )}

        {/* Memory Tab */}
        {activeTab === "memory" && (
          <div>
            {/* Rules */}
            <div style={{ marginBottom: "16px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                <span style={{ fontSize: "11px", fontWeight: "600", color: "var(--text-secondary)" }}>GUIDELINES & RULES</span>
              </div>
              <div style={{ display: "flex", gap: "6px", marginBottom: "8px" }}>
                <input
                  type="text"
                  placeholder="e.g. Always write python3"
                  value={newRule}
                  onChange={(e) => setNewRule(e.target.value)}
                  className="settings-input"
                  style={{ padding: "6px" }}
                />
                <button className="btn-primary" style={{ padding: "0 12px" }} onClick={handleAddRule}>+</button>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
                {rules.map((rule, idx) => (
                  <div key={idx} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "11px", background: "hsla(224, 20%, 30%, 0.2)", padding: "4px 8px", borderRadius: "4px" }}>
                    <span style={{ textOverflow: "ellipsis", overflow: "hidden", whiteSpace: "nowrap", maxWidth: "80%" }}>{rule}</span>
                    <span onClick={() => handleRemoveRule(idx)} style={{ color: "var(--color-accent-red)", cursor: "pointer" }}>✕</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Prohibited Paths */}
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "8px" }}>
                <span style={{ fontSize: "11px", fontWeight: "600", color: "var(--text-secondary)" }}>PROHIBITED PATHS</span>
              </div>
              <div style={{ display: "flex", gap: "6px", marginBottom: "8px" }}>
                <input
                  type="text"
                  placeholder="e.g. C:\Windows"
                  value={newPath}
                  onChange={(e) => setNewPath(e.target.value)}
                  className="settings-input"
                  style={{ padding: "6px" }}
                />
                <button className="btn-primary" style={{ padding: "0 12px" }} onClick={handleAddPath}>+</button>
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
                {doNotTouch.map((path, idx) => (
                  <div key={idx} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "11px", background: "hsla(224, 20%, 30%, 0.2)", padding: "4px 8px", borderRadius: "4px" }}>
                    <span style={{ textOverflow: "ellipsis", overflow: "hidden", whiteSpace: "nowrap", maxWidth: "80%" }} title={path}>{path}</span>
                    <span onClick={() => handleRemovePath(idx)} style={{ color: "var(--color-accent-red)", cursor: "pointer" }}>✕</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Prompts Tab */}
        {activeTab === "prompts" && (
          <div>
            <div className="settings-group">
              <label className="settings-label">Select Specialist Agent</label>
              <select className="settings-select" value={selectedAgent} onChange={(e) => handleAgentChange(e.target.value)}>
                {availableAgents.map(a => <option key={a} value={a}>{a}</option>)}
              </select>
            </div>
            
            <div className="settings-group">
              <label className="settings-label">System Instructions</label>
              <textarea 
                className="settings-input"
                style={{ height: "180px", fontFamily: "var(--font-sans)", fontSize: "12px", resize: "none", lineHeight: "1.4" }}
                value={systemPromptText}
                onChange={(e) => setSystemPromptText(e.target.value)}
              />
            </div>
            
            <button className="btn-primary" style={{ width: "100%", padding: "8px 0" }} onClick={handleSavePrompt}>
              UPDATE AGENT INSTRUCTIONS
            </button>
          </div>
        )}

        {/* Simulator Tab */}
        {activeTab === "simulator" && (
          <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <p style={{ fontSize: "11px", color: "var(--text-muted)", fontStyle: "italic", marginBottom: "4px" }}>
              Test visual features and interactive modals immediately without running backend tasks:
            </p>
            
            <button 
              className="btn-primary" 
              style={{ padding: "8px 0", background: "hsla(263, 85%, 65%, 0.2)", border: "1px solid var(--color-primary)", color: "var(--text-primary)" }}
              onClick={() => onSimulateAction("modal")}
            >
              ⚡ SIMULATE SAFETY CHECK OVERLAY
            </button>
            
            <button 
              className="btn-primary" 
              style={{ padding: "8px 0", background: "hsla(172, 85%, 45%, 0.15)", border: "1px solid var(--color-secondary)", color: "var(--text-primary)" }}
              onClick={() => onSimulateAction("spawn")}
            >
              ⚡ SPAWN DYNAMIC AGENT CARD
            </button>

            <button 
              className="btn-primary" 
              style={{ padding: "8px 0", background: "hsla(200, 80%, 55%, 0.15)", border: "1px solid var(--color-accent-blue)", color: "var(--text-primary)" }}
              onClick={() => onSimulateAction("logs")}
            >
              ⚡ STREAM DUMMY TERMINAL LOGS
            </button>
          </div>
        )}

      </div>
    </div>
  );
}
