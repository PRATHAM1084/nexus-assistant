import React, { useState, useEffect, useRef } from "react";
import ChatInterface from "./components/ChatInterface";
import SettingsPanel from "./components/SettingsPanel";
import ConsoleLog from "./components/ConsoleLog";
import AgentStatus from "./components/AgentStatus";
import ConfirmModal from "./components/ConfirmModal";

export default function App() {
  const [socketConnected, setSocketConnected] = useState(false);
  const [messages, setMessages] = useState([]);
  const [logs, setLogs] = useState([]);
  const [agents, setAgents] = useState([]);
  const [agentStatuses, setAgentStatuses] = useState({
    Orchestrator: "idle",
    CmdAgent: "idle",
    FileAgent: "idle",
    RegistryAgent: "idle",
    WebAgent: "idle",
    AutoAgent: "idle",
  });
  
  const [stats, setStats] = useState({ cpu: 0, ram: 0, disk: 0 });
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [activeApprovalRequest, setActiveApprovalRequest] = useState(null);
  const [config, setConfig] = useState(null);
  const [memory, setMemory] = useState(null);
  const [isWaiting, setIsWaiting] = useState(false);
  const socketRef = useRef(null);

  useEffect(() => {
    fetchSettings();
    fetchMemory();
    fetchAgents();
    connectWebSocket();

    return () => {
      if (socketRef.current) {
        socketRef.current.close();
      }
    };
  }, []);

  // Resolve base host dynamically to support single-origin exe execution
  const getBaseUrl = () => {
    return window.location.origin === "null" || window.location.hostname === "localhost" && window.location.port === "5173"
      ? "http://localhost:8000" 
      : "";
  };

  const getWsUrl = () => {
    const isDev = window.location.port === "5173";
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = isDev ? "localhost:8000" : window.location.host;
    return `${protocol}//${host}/ws`;
  };

  const fetchSettings = async () => {
    try {
      const res = await fetch(`${getBaseUrl()}/api/settings`);
      const data = await res.json();
      setConfig(data);
    } catch (e) {
      console.error("Failed to load settings:", e);
    }
  };

  const fetchMemory = async () => {
    try {
      const res = await fetch(`${getBaseUrl()}/api/memory`);
      const data = await res.json();
      setMemory(data);
    } catch (e) {
      console.error("Failed to load memory profile:", e);
    }
  };

  const fetchAgents = async () => {
    try {
      const res = await fetch(`${getBaseUrl()}/api/agents`);
      const data = await res.json();
      setAgents(data.agents);
    } catch (e) {
      console.error("Failed to load active agents:", e);
    }
  };

  const connectWebSocket = () => {
    const ws = new WebSocket(getWsUrl());
    socketRef.current = ws;

    ws.onopen = () => {
      setSocketConnected(true);
      console.log("Connected to system agent core WebSocket.");
    };

    ws.onclose = () => {
      setSocketConnected(false);
      console.log("WebSocket disconnected. Retrying in 3 seconds...");
      setTimeout(connectWebSocket, 3000);
    };

    ws.onerror = (err) => {
      console.error("WebSocket error:", err);
    };

    ws.onmessage = (event) => {
      const payload = JSON.parse(event.data);
      
      switch (payload.type) {
        case "system":
          setLogs((prev) => [...prev, { stream: "info", message: payload.message }]);
          break;
          
        case "system_stats":
          setStats({
            cpu: payload.cpu,
            ram: payload.ram,
            disk: payload.disk
          });
          break;
          
        case "log":
          if (payload.message.startsWith("agent_status_change:")) {
            const parts = payload.message.split(":");
            const agentName = parts[1];
            const status = parts[2];
            setAgentStatuses((prev) => ({ ...prev, [agentName]: status }));
          } else if (payload.message.startsWith("agent_spawned:")) {
            const agentName = payload.message.split(":")[1];
            setAgentStatuses((prev) => ({ ...prev, [agentName]: "idle" }));
            fetchAgents();
          } else {
            setLogs((prev) => [...prev, { stream: payload.stream, message: payload.message }]);
          }
          break;
          
        case "approval_request":
          setActiveApprovalRequest(payload);
          setIsModalOpen(true);
          break;
          
        case "chat_response":
          setMessages((prev) => [...prev, { role: "assistant", content: payload.content }]);
          setIsWaiting(false);
          break;
          
        default:
          break;
      }
    };
  };

  const handleSendMessage = (text) => {
    if (!socketConnected || isWaiting) return;
    
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setIsWaiting(true);
    
    socketRef.current.send(JSON.stringify({
      type: "chat",
      message: text,
      provider: config?.provider,
      model: config?.provider === "ollama" ? config?.ollama_model : config?.gemini_model,
    }));
  };

  const handleApprovalResponse = (token, approved, userNotes) => {
    setIsModalOpen(false);
    setActiveApprovalRequest(null);
    
    if (token === "simulation-token") {
      setLogs((prev) => [
        ...prev, 
        { 
          stream: approved ? "stdout" : "stderr", 
          message: `SIMULATION FEEDBACK: Operational permission ${approved ? "APPROVED" : "DENIED"} by user. Notes: "${userNotes || "None"}"` 
        }
      ]);
      return;
    }

    if (socketConnected) {
      socketRef.current.send(JSON.stringify({
        type: "approval_response",
        token,
        approved,
        user_notes: userNotes
      }));
    }
  };

  const handleSaveConfig = async (newConfig) => {
    try {
      const res = await fetch(`${getBaseUrl()}/api/settings`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newConfig)
      });
      const data = await res.json();
      if (data.status === "success") {
        setConfig((prev) => ({ ...prev, ...newConfig }));
        setLogs((prev) => [...prev, { stream: "info", message: "⚙️ System configurations saved successfully." }]);
        fetchSettings();
      }
    } catch (e) {
      console.error("Save config failed:", e);
    }
  };

  const handleSaveMemory = async (rulesList, doNotTouchList) => {
    try {
      const res = await fetch(`${getBaseUrl()}/api/memory`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rules: rulesList, do_not_touch: doNotTouchList })
      });
      const data = await res.json();
      if (data.status === "success") {
        setMemory({ rules: rulesList, do_not_touch: doNotTouchList });
        setLogs((prev) => [...prev, { stream: "info", message: "💾 Memory rules saved successfully." }]);
      }
    } catch (e) {
      console.error("Save memory failed:", e);
    }
  };

  const handleSimulateAction = (actionType) => {
    if (actionType === "modal") {
      setActiveApprovalRequest({
        token: "simulation-token",
        action_type: "registry_write",
        details: "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Environment\\PATH += ;C:\\Users\\Pratham\\NexusTools",
        justification: "Simulation demonstrating registry write lockouts. The backend pauses execution until approved."
      });
      setIsModalOpen(true);
    } else if (actionType === "spawn") {
      setAgents((prev) => {
        if (prev.some((a) => a.name === "SQLOptimizerAgent")) return prev;
        return [
          ...prev,
          {
            name: "SQLOptimizerAgent",
            type: "dynamic",
            tools: ["read_local_file", "run_shell_command"],
            system_prompt: "Generated dynamically to handle database optimization tasks."
          }
        ];
      });
      setLogs((prev) => [...prev, { stream: "info", message: "🛠️ Simulated spawning: SQLOptimizerAgent" }]);
      setAgentStatuses((prev) => ({ ...prev, SQLOptimizerAgent: "idle" }));
    } else if (actionType === "logs") {
      const dummyLines = [
        { stream: "info", message: "💭 [Orchestrator]: Analyzing database query performance..." },
        { stream: "info", message: "🔧 [Orchestrator] Spawning specialist 'SQLOptimizerAgent'..." },
        { stream: "info", message: "💻 Running command: EXPLAIN ANALYZE SELECT * FROM users WHERE status = 'active';" },
        { stream: "stdout", message: "-> Seq Scan on users  (cost=0.00..15.40 rows=153 width=234) (actual time=0.012..0.084 rows=150 loops=1)" },
        { stream: "stdout", message: "Planning Time: 0.086 ms" },
        { stream: "stdout", message: "Execution Time: 0.114 ms" },
        { stream: "info", message: "↩️ Command completed with exit code 0" },
        { stream: "info", message: "💭 [Orchestrator]: Query is performing sequence scan. Recommending index creation on 'status'." }
      ];
      dummyLines.forEach((line, idx) => {
        setTimeout(() => {
          setLogs((prev) => [...prev, line]);
        }, idx * 500);
      });
    }
  };

  return (
    <div className="app-container">
      {/* Header bar */}
      <header className="app-header">
        <div className="logo-section">
          <div className="logo-indicator" />
          <h1 className="app-title">NEXUSAGENT COMMAND CONSOLE</h1>
        </div>
        
        <div className="header-status">
          <span style={{ fontSize: "12px", color: socketConnected ? "var(--color-secondary)" : "var(--color-accent-red)" }}>
            {socketConnected ? "● CORE ACTIVE" : "○ CORE OFFLINE - RECONNECTING..."}
          </span>
          {config && (
            <div className={`mode-badge ${config.provider}`}>
              {config.provider.replace("_", " ")}
            </div>
          )}
        </div>
      </header>

      {/* Sidebar Panel */}
      <aside className="app-sidebar">
        <SettingsPanel 
          configData={config}
          onSaveConfig={handleSaveConfig}
          memoryData={memory}
          onSaveMemory={handleSaveMemory}
          systemStats={stats}
          onSimulateAction={handleSimulateAction}
        />
        
        <div style={{ borderTop: "1px solid var(--bg-glass-border)", paddingTop: "16px", overflowY: "auto", maxHeight: "250px" }}>
          <AgentStatus 
            agents={agents}
            statuses={agentStatuses}
          />
        </div>
      </aside>

      {/* Main Workspace */}
      <main className="app-workspace">
        <ChatInterface 
          messages={messages}
          onSendMessage={handleSendMessage}
          isWaiting={isWaiting}
        />
        
        <ConsoleLog 
          logs={logs}
          onClear={() => setLogs([])}
        />
      </main>

      {/* Security Confirm Overlay */}
      <ConfirmModal 
        isOpen={isModalOpen}
        request={activeApprovalRequest}
        onRespond={handleApprovalResponse}
      />
    </div>
  );
}
