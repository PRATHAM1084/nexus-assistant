import json
import re
import asyncio
from models.router import generate_response
from agents.specialists import get_agent, spawn_dynamic_agent, STATIC_AGENTS, DYNAMIC_AGENTS
import state

# Orchestrator-specific tools
async def delegate_task(agent_name: str, task: str, provider: str = None, model: str = None, api_key: str = "", ollama_host: str = "") -> dict:
    """Delegates a specific subtask to a static or dynamic specialist agent."""
    agent = get_agent(agent_name)
    if not agent:
        return {"status": "error", "message": f"Specialist Agent '{agent_name}' does not exist. Create it first using 'create_specialist'."}
        
    await state.broadcast_log(f"🧠 [Orchestrator] Delegating to '{agent_name}': {task}", "info")
    
    # Run the specialist agent
    response = await agent.run(
        task=task,
        provider=provider,
        model=model,
        api_key=api_key,
        ollama_host=ollama_host
    )
    
    return {
        "status": "success",
        "agent": agent_name,
        "result": response
    }

async def create_specialist(agent_name: str, instructions: str, tools: list[str]) -> dict:
    """Spawns a new specialist agent dynamically with custom prompt and tools."""
    await state.broadcast_log(f"🛠️ [Orchestrator] Spawning dynamic agent '{agent_name}' with tools {tools}", "info")
    
    agent = spawn_dynamic_agent(agent_name, instructions, tools)
    
    # Broadcast new agent event to UI
    await state.broadcast_log(f"agent_spawned:{agent_name}", "agent")
    
    return {
        "status": "success",
        "message": f"Dynamic agent '{agent_name}' spawned successfully."
    }

async def update_memory_rules(rule: str, category: str = "rules") -> dict:
    """Adds a new rule or constraint to persistent memory."""
    cat = category.lower().strip()
    if cat not in ("rules", "do_not_touch"):
        return {"status": "error", "message": "Category must be 'rules' or 'do_not_touch'."}
        
    if rule not in state.memory_data[cat]:
        state.memory_data[cat].append(rule)
        state.save_memory()
        await state.broadcast_log(f"💾 Added to memory ({cat}): {rule}", "info")
        return {"status": "success", "message": f"Added to memory ({cat}): {rule}"}
        
    return {"status": "success", "message": "Rule already exists in memory."}

async def list_active_agents() -> dict:
    """Lists all available agents in the pool."""
    active = list(STATIC_AGENTS.keys()) + list(DYNAMIC_AGENTS.keys())
    return {"status": "success", "agents": active}

# Orchestrator Tool Map
ORCH_TOOL_MAP = {
    "delegate_task": delegate_task,
    "create_specialist": create_specialist,
    "update_memory_rules": update_memory_rules,
    "list_active_agents": list_active_agents
}

# Orchestrator Tool Schemas
ORCH_TOOL_SCHEMAS = {
    "delegate_task": {
        "description": "Delegates a focused subtask to an active agent (e.g. CmdAgent for PowerShell, FileAgent for files, WebAgent for research).",
        "args": {"agent_name": "Name of the agent", "task": "Task description"}
    },
    "create_specialist": {
        "description": "Creates a new specialist agent on-the-fly. Call this if none of the default agents are suited for a unique task.",
        "args": {
            "agent_name": "Unique name of the agent (e.g. GitAgent, ImageEditorAgent)",
            "instructions": "Detailed system prompt defining its role and guidelines",
            "tools": "List of tools it can use: ['run_shell_command', 'read_local_file', 'write_local_file', 'search_files', 'list_local_dir', 'read_registry', 'write_registry', 'ddg_search', 'fetch_webpage']"
        }
    },
    "update_memory_rules": {
        "description": "Updates persistent user rules/directives in memory.",
        "args": {
            "rule": "The new instruction (e.g., 'Never install package X')",
            "category": "'rules' (general instructions) or 'do_not_touch' (folders/system changes to avoid)"
        }
    },
    "list_active_agents": {
        "description": "Lists all active static and dynamic agents.",
        "args": {}
    }
}

class Orchestrator:
    def __init__(self):
        self.name = "Orchestrator"

    def get_tool_descriptions(self) -> str:
        desc = []
        for name, schema in ORCH_TOOL_SCHEMAS.items():
            desc.append(f"- Name: {name}\n  Description: {schema['description']}\n  Args: {json.dumps(schema['args'])}")
        return "\n".join(desc)

    async def chat(self, user_message: str, chat_history: list = None, provider: str = None, model: str = None, api_key: str = "", ollama_host: str = "") -> str:
        """
        Coordinates execution to respond to user's chat message.
        """
        if chat_history is None:
            chat_history = []
            
        state.load_memory()
        
        memory_rules = "\n".join([f"- {r}" for r in state.memory_data.get("rules", [])])
        do_not_touch = "\n".join([f"- {d}" for d in state.memory_data.get("do_not_touch", [])])
        
        orchestrator_prompt = f"""You are the Central AI Orchestrator of 'NexusAgent' running locally on the user's PC with Admin Access.
Your job is to receive the user's command, analyze it, and delegate tasks to specialist agents to get it done.

Active Memory Rules (MUST follow):
{memory_rules}

Absolute Constraints (DO NOT TOUCH/MODIFY):
{do_not_touch}

Available Default Specialists:
- CmdAgent (Tools: run_shell_command)
- FileAgent (Tools: list_local_dir, read_local_file, write_local_file, search_files)
- RegistryAgent (Tools: read_registry, write_registry)
- WebAgent (Tools: ddg_search, fetch_webpage)

If you need a specialist that doesn't exist (e.g., a GitAgent to push commits, or an ImageGenAgent to draw), you MUST spawn it using 'create_specialist' first, then delegate to it.

Available Orchestrator Tools:
{self.get_tool_descriptions()}

ReAct Execution Instructions:
You must run tools in a loop. For each step, output:
Thoughts: <your reasoning about what to do next, how to break down the task, or what agent to call>
ToolCall: {{"tool": "<tool_name>", "args": {{"arg_name": "arg_value"}}}}

Once you have gathered all results or completed the task, output:
FinalAnswer: <your final comprehensive response to the user summarizing what you did>

Do not write code or run commands yourself. You must delegate to specialists. Always review specialist replies.
If an agent encounters an error, examine it, explain it, and decide whether to search the web for solutions, create a new subagent, or retry.
Current User Query: {user_message}
"""
        
        loop_count = 0
        max_loops = 10
        current_history = [{"role": "user", "content": orchestrator_prompt}]
        
        await state.broadcast_log(f"🧠 Orchestrator received query: '{user_message}'", "info")
        await state.broadcast_log("agent_status_change:Orchestrator:active", "agent")

        while loop_count < max_loops:
            loop_count += 1
            
            # Assemble current conversation prompt
            full_prompt = ""
            for item in current_history:
                role = "User" if item["role"] == "user" else "Assistant"
                full_prompt += f"{role}: {item['content']}\n"
            full_prompt += "Assistant:"

            try:
                # Query LLM (can be Gemini CLI, Gemini API, or Ollama)
                response_text = generate_response(
                    prompt=full_prompt,
                    provider=provider,
                    model=model,
                    api_key=api_key,
                    ollama_host=ollama_host
                )
            except Exception as e:
                error_msg = f"Orchestrator LLM error: {str(e)}"
                await state.broadcast_log(error_msg, "stderr")
                await state.broadcast_log("agent_status_change:Orchestrator:error", "agent")
                return f"Orchestrator encountered a system error: {str(e)}"

            current_history.append({"role": "assistant", "content": response_text})

            # Broadcast thoughts
            thoughts_match = re.search(r'Thoughts:\s*(.*?)(?:ToolCall:|FinalAnswer:|$)', response_text, re.DOTALL | re.IGNORECASE)
            if thoughts_match:
                thoughts = thoughts_match.group(1).strip()
                await state.broadcast_log(f"💭 [Orchestrator]: {thoughts}", "info")

            # Check for tool call
            tool_match = re.search(r'ToolCall:\s*(\{.*?\})', response_text, re.DOTALL | re.IGNORECASE)
            if tool_match:
                tool_json_str = tool_match.group(1).strip()
                try:
                    tool_call = json.loads(tool_json_str)
                    tool_name = tool_call.get("tool")
                    tool_args = tool_call.get("args", {})
                    
                    if tool_name not in ORCH_TOOL_MAP:
                        raise ValueError(f"Orchestrator tool '{tool_name}' is not registered.")
                        
                    await state.broadcast_log(f"🔧 [Orchestrator] Calling tool '{tool_name}'", "info")
                    
                    # Execute Orchestrator tool
                    tool_func = ORCH_TOOL_MAP[tool_name]
                    
                    # If delegating task, pass the provider settings so the subagent uses the same model
                    if tool_name == "delegate_task":
                        tool_result = await tool_func(
                            **tool_args, 
                            provider=provider,
                            model=model,
                            api_key=api_key,
                            ollama_host=ollama_host
                        )
                    else:
                        tool_result = await tool_func(**tool_args)
                    
                    result_str = json.dumps(tool_result)
                    current_history.append({"role": "user", "content": f"ToolResult: {result_str}"})
                    await state.broadcast_log(f"🔄 [Orchestrator] Tool response: {result_str[:250]}...", "info")
                    
                except Exception as e:
                    err_msg = f"Orchestrator tool execution failed: {str(e)}"
                    await state.broadcast_log(err_msg, "stderr")
                    current_history.append({"role": "user", "content": f"ToolResultError: {err_msg}"})

            # Check for final answer
            final_match = re.search(r'FinalAnswer:\s*(.*)', response_text, re.DOTALL | re.IGNORECASE)
            if final_match:
                final_answer = final_match.group(1).strip()
                await state.broadcast_log("🎯 [Orchestrator] Finished task delegation.", "info")
                await state.broadcast_log("agent_status_change:Orchestrator:idle", "agent")
                
                # Update memory summary
                state.memory_data["history_summary"] = f"Finished user query: '{user_message[:50]}...'"
                state.save_memory()
                return final_answer

        await state.broadcast_log("⚠️ [Orchestrator] Loop limit reached.", "stderr")
        await state.broadcast_log("agent_status_change:Orchestrator:idle", "agent")
        return "Orchestrator timed out trying to resolve your request."
