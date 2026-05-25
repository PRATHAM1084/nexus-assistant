import json
import re
import asyncio
from models.router import generate_response
from tools.shell import run_shell_command
from tools.filesystem import read_local_file, write_local_file, search_files, list_local_dir
from tools.registry import read_registry, write_registry
from tools.browser import ddg_search, fetch_webpage
from tools.gui import capture_screenshot, click_coordinate, type_text
import state

# Map of tool names to Python async functions
TOOL_MAP = {
    "run_shell_command": run_shell_command,
    "read_local_file": read_local_file,
    "write_local_file": write_local_file,
    "search_files": search_files,
    "list_local_dir": list_local_dir,
    "read_registry": read_registry,
    "write_registry": write_registry,
    "ddg_search": ddg_search,
    "fetch_webpage": fetch_webpage,
    "capture_screenshot": capture_screenshot,
    "click_coordinate": click_coordinate,
    "type_text": type_text
}

# Documentation schema for tools to inject into system prompts
TOOL_SCHEMAS = {
    "run_shell_command": {
        "description": "Executes a PowerShell command on the Windows PC. Prompts user if command is system-modifying.",
        "args": {"command": "The exact shell command line", "justification": "Why this command is needed"}
    },
    "read_local_file": {
        "description": "Reads the entire contents of a local file.",
        "args": {"filepath": "Absolute path to the file"}
    },
    "write_local_file": {
        "description": "Writes contents to a local file. Prompts user if path is in sensitive directories.",
        "args": {"filepath": "Absolute path to the file", "content": "Text content to write", "justification": "Why writing this file is needed"}
    },
    "search_files": {
        "description": "Searches for files matching a glob pattern in a folder recursively.",
        "args": {"directory": "Base directory path", "pattern": "Glob pattern (e.g. *.js, *config*)"}
    },
    "list_local_dir": {
        "description": "Lists all children items inside a directory.",
        "args": {"directory": "Absolute path to directory"}
    },
    "read_registry": {
        "description": "Reads a Windows Registry key value.",
        "args": {"hive": "Registry hive (HKLM, HKCU, etc.)", "subkey": "Registry subkey path", "name": "Value name"}
    },
    "write_registry": {
        "description": "Creates or updates a Windows Registry value. Always prompts user for approval.",
        "args": {"hive": "Registry hive", "subkey": "Registry subkey path", "name": "Value name", "value_type": "REG_SZ or REG_DWORD", "data": "Value data to write", "justification": "Why this edit is needed"}
    },
    "ddg_search": {
        "description": "Searches DuckDuckGo and returns top titles, snippets, and URLs.",
        "args": {"query": "Search search query"}
    },
    "fetch_webpage": {
        "description": "Fetches a URL page and returns raw text content.",
        "args": {"url": "The website address"}
    },
    "capture_screenshot": {
        "description": "Takes a screenshot of the computer screen and saves it as an image file in the workspace.",
        "args": {"filename": "Name of screenshot file (e.g. screen1.png)"}
    },
    "click_coordinate": {
        "description": "Clicks a coordinate position (x, y) on the screen. Tends to prompt for approval.",
        "args": {"x": "X pixel coordinate", "y": "Y pixel coordinate", "justification": "Why clicking here is needed"}
    },
    "type_text": {
        "description": "Types a text string on the keyboard at the current active typing cursor.",
        "args": {"text": "String of keys to type", "justification": "Why typing this text is needed"}
    }
}

class Agent:
    def __init__(self, name: str, system_prompt: str, tools: list[str]):
        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools

    def get_tool_descriptions(self) -> str:
        desc = []
        for t in self.tools:
            if t in TOOL_SCHEMAS:
                desc.append(f"- Name: {t}\n  Description: {TOOL_SCHEMAS[t]['description']}\n  Args: {json.dumps(TOOL_SCHEMAS[t]['args'])}")
        return "\n".join(desc)

    async def run(self, task: str, chat_history: list = None, provider: str = None, model: str = None, api_key: str = "", ollama_host: str = "") -> str:
        """
        Runs the ReAct loop for this agent.
        """
        if chat_history is None:
            chat_history = []

        history_text = ""
        for msg in chat_history:
            role = "User" if msg["role"] == "user" else "Assistant"
            history_text += f"{role}: {msg['content']}\n"

        # Load dynamic rules from memory
        memory_rules = "\n".join([f"- {r}" for r in state.memory_data.get("rules", [])])
        do_not_touch = "\n".join([f"- {d}" for d in state.memory_data.get("do_not_touch", [])])

        agent_prompt = f"""You are the Specialist Agent '{self.name}'.
System Prompt:
{self.system_prompt}

Active Memory Guidelines (MUST BE FOLLOWED):
{memory_rules}

Absolute Constraints (DO NOT TOUCH OR MODIFY):
{do_not_touch}

Available Tools:
{self.get_tool_descriptions()}

ReAct Execution Instructions:
You can run tools in a loop. For each step, output:
Thoughts: <your reasoning about what to do next>
ToolCall: {{"tool": "<tool_name>", "args": {{"arg_name": "arg_value"}}}}

Once you have gathered all necessary information or completed the task, output:
FinalAnswer: <your final response to the user or orchestrator>

Example structure:
Thoughts: I need to check directory contents.
ToolCall: {{"tool": "list_local_dir", "args": {{"directory": "C:\\Users\\Pratham"}} }}
(Wait for tool response)
Thoughts: I see the file. Now I will read it.
ToolCall: {{"tool": "read_local_file", "args": {{"filepath": "C:\\Users\\Pratham\\test.txt"}} }}
(Wait for tool response)
Thoughts: File content shows success. I am ready to output.
FinalAnswer: The content of the file is X.

You must only call tools in the specified ToolCall JSON format. Do not combine thoughts and final answer in the same step.
Current Task: {task}
"""
        
        loop_count = 0
        max_loops = 12
        current_history = [{"role": "user", "content": agent_prompt}]
        
        await state.broadcast_log(f"🤖 Agent '{self.name}' starting task: {task[:60]}...", "info")
        await state.broadcast_log(f"agent_status_change:{self.name}:active", "agent")

        while loop_count < max_loops:
            loop_count += 1
            
            # Format the conversation prompt for the model
            full_prompt = ""
            for item in current_history:
                role = "User" if item["role"] == "user" else "Assistant"
                full_prompt += f"{role}: {item['content']}\n"
                
            full_prompt += "Assistant:"

            try:
                # Query LLM
                response_text = generate_response(
                    prompt=full_prompt,
                    provider=provider,
                    model=model,
                    api_key=api_key,
                    ollama_host=ollama_host
                )
            except Exception as e:
                error_msg = f"LLM error in agent loop: {str(e)}"
                await state.broadcast_log(error_msg, "stderr")
                await state.broadcast_log(f"agent_status_change:{self.name}:error", "agent")
                return f"Agent {self.name} encountered an error: {str(e)}"

            # Append assistant response to local history
            current_history.append({"role": "assistant", "content": response_text})

            # Broadcast thoughts to console log
            thoughts_match = re.search(r'Thoughts:\s*(.*?)(?:ToolCall:|FinalAnswer:|$)', response_text, re.DOTALL | re.IGNORECASE)
            if thoughts_match:
                thoughts = thoughts_match.group(1).strip()
                await state.broadcast_log(f"💭 [{self.name}]: {thoughts}", "info")

            # Check for tool call
            tool_match = re.search(r'ToolCall:\s*(\{.*?\})', response_text, re.DOTALL | re.IGNORECASE)
            if tool_match:
                tool_json_str = tool_match.group(1).strip()
                try:
                    tool_call = json.loads(tool_json_str)
                    tool_name = tool_call.get("tool")
                    tool_args = tool_call.get("args", {})
                    
                    if tool_name not in self.tools or tool_name not in TOOL_MAP:
                        raise ValueError(f"Tool '{tool_name}' is not in your allowed tools list or not registered.")
                        
                    await state.broadcast_log(f"🔧 [{self.name}] Calling tool '{tool_name}' with args {json.dumps(tool_args)}", "info")
                    
                    # Execute tool
                    tool_func = TOOL_MAP[tool_name]
                    tool_result = await tool_func(**tool_args)
                    
                    # Append result to prompt history
                    result_str = json.dumps(tool_result)
                    current_history.append({"role": "user", "content": f"ToolResult: {result_str}"})
                    await state.broadcast_log(f"🔄 [{self.name}] Tool response: {result_str[:200]}...", "info")
                    
                except Exception as e:
                    err_msg = f"Tool execution failed: {str(e)}"
                    await state.broadcast_log(err_msg, "stderr")
                    current_history.append({"role": "user", "content": f"ToolResultError: {err_msg}"})
            
            # Check for final answer
            final_match = re.search(r'FinalAnswer:\s*(.*)', response_text, re.DOTALL | re.IGNORECASE)
            if final_match:
                final_answer = final_match.group(1).strip()
                await state.broadcast_log(f"🎯 [{self.name}] Completed: {final_answer[:100]}...", "info")
                await state.broadcast_log(f"agent_status_change:{self.name}:idle", "agent")
                return final_answer

        await state.broadcast_log(f"⚠️ [{self.name}] Loop limit reached.", "stderr")
        await state.broadcast_log(f"agent_status_change:{self.name}:idle", "agent")
        return "Agent failed to complete task within max execution cycles."

# Static Agent Definitions
STATIC_AGENTS = {
    "CmdAgent": Agent(
        name="CmdAgent",
        system_prompt="You are a Windows System Admin Agent. You specialize in analyzing system states, checking running programs, and executing PowerShell commands to diagnose issues, install packages, and manage processes. Keep commands clean.",
        tools=["run_shell_command"]
    ),
    "FileAgent": Agent(
        name="FileAgent",
        system_prompt="You are a File Explorer Agent. You specialize in navigating directories, searching for specific files, reading log files or source code, and writing/updating files in the workspace.",
        tools=["read_local_file", "write_local_file", "search_files", "list_local_dir"]
    ),
    "RegistryAgent": Agent(
        name="RegistryAgent",
        system_prompt="You are a Windows Registry Agent. You specialize in reading configurations and modifying keys in HKCU and HKLM. Registry modifications are sensitive; make sure parameters are exact.",
        tools=["read_registry", "write_registry"]
    ),
    "WebAgent": Agent(
        name="WebAgent",
        system_prompt="You are a Research Agent. You search search engines and scrape documentation pages to gather solutions for terminal errors, API keys, or coding frameworks.",
        tools=["ddg_search", "fetch_webpage"]
    ),
    "AutoAgent": Agent(
        name="AutoAgent",
        system_prompt="You are a Graphical UI Automation Agent. You click coordinates, write texts on keyboard, and capture screenshots. Always capture a screenshot first to check the current layout before clicking/typing.",
        tools=["capture_screenshot", "click_coordinate", "type_text"]
    )
}

# Registry for dynamic subagents spawned on the fly
DYNAMIC_AGENTS = {}

def get_agent(name: str) -> Agent:
    """Gets agent by name (static or dynamic)."""
    if name in STATIC_AGENTS:
        return STATIC_AGENTS[name]
    elif name in DYNAMIC_AGENTS:
        return DYNAMIC_AGENTS[name]
    return None

def spawn_dynamic_agent(name: str, instructions: str, tools: list[str]) -> Agent:
    """Spawns a new specialist agent dynamically."""
    # Filter tools to make sure they exist
    valid_tools = [t for t in tools if t in TOOL_MAP]
    if not valid_tools:
        # Fallback to general read/write
        valid_tools = ["read_local_file", "write_local_file"]
        
    new_agent = Agent(name=name, system_prompt=instructions, tools=valid_tools)
    DYNAMIC_AGENTS[name] = new_agent
    return new_agent
