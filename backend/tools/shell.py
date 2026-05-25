import asyncio
import subprocess
import sys
import os
import config
import state

def is_critical_command(cmd: str) -> bool:
    """Checks if a command contains keywords that modify the system."""
    cmd_lower = cmd.lower()
    for kw in config.CRITICAL_COMMANDS:
        if kw in cmd_lower:
            return True
    return False

async def run_shell_command(command: str, justification: str = "Execute shell command") -> dict:
    """
    Executes a shell command in PowerShell. 
    Streams stdout/stderr in real-time to front-end WebSockets.
    Checks and prompts for user confirmation if it is a critical command or strict mode.
    """
    # 1. Check permissions
    is_critical = is_critical_command(command)
    if config.APPROVAL_MODE == "strict" or (config.APPROVAL_MODE == "standard" and is_critical):
        approved = await state.request_user_approval(
            action_type="system_command", 
            details=command, 
            justification=justification
        )
        if not approved:
            return {
                "status": "denied",
                "stdout": "",
                "stderr": "Command execution denied by user permission settings.",
                "exit_code": -1
            }

    await state.broadcast_log(f"💻 Running command: {command}", "info")

    # On Windows, launch PowerShell. On other OS, use default shell.
    if sys.platform == "win32":
        shell_cmd = ["powershell", "-NoProfile", "-NonInteractive", "-Command", command]
    else:
        shell_cmd = ["/bin/sh", "-c", command]

    try:
        # Start the process
        process = await asyncio.create_subprocess_exec(
            *shell_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        )

        stdout_chunks = []
        stderr_chunks = []

        # Helper to read stream and broadcast
        async def read_stream(stream, name, chunks):
            while True:
                line = await stream.readline()
                if not line:
                    break
                decoded_line = line.decode('utf-8', errors='ignore')
                chunks.append(decoded_line)
                # Broadcast real-time stdout/stderr lines to the WebUI console
                await state.broadcast_log(decoded_line.rstrip(), name)

        # Read stdout and stderr concurrently
        await asyncio.gather(
            read_stream(process.stdout, "stdout", stdout_chunks),
            read_stream(process.stderr, "stderr", stderr_chunks)
        )

        # Wait for the process to terminate
        exit_code = await process.wait()
        
        full_stdout = "".join(stdout_chunks)
        full_stderr = "".join(stderr_chunks)
        
        await state.broadcast_log(f"↩️ Command completed with exit code {exit_code}", "info")
        
        return {
            "status": "success" if exit_code == 0 else "error",
            "stdout": full_stdout,
            "stderr": full_stderr,
            "exit_code": exit_code
        }

    except Exception as e:
        error_msg = f"Failed to execute command: {str(e)}"
        await state.broadcast_log(error_msg, "stderr")
        return {
            "status": "error",
            "stdout": "",
            "stderr": error_msg,
            "exit_code": -99
        }
