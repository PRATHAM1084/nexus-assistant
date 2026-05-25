import subprocess
import shutil

def query_gemini_cli(prompt: str, model: str = None) -> str:
    """
    Queries the locally installed gemini CLI by piping the prompt to stdin.
    Cleans up any terminal warnings from the output.
    """
    # Find gemini CLI in PATH
    gemini_path = shutil.which("gemini")
    if not gemini_path:
        raise FileNotFoundError("The 'gemini' CLI tool was not found in the system PATH. Please verify installation.")

    cmd = [gemini_path, "-o", "text"]
    if model:
        cmd.extend(["-m", model])

    try:
        # Run process and pipe stdin
        process = subprocess.run(
            cmd,
            input=prompt,
            text=True,
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
            encoding="utf-8",
            errors="ignore"
        )
        
        if process.returncode != 0:
            error_msg = process.stderr.strip()
            raise RuntimeError(f"Gemini CLI error (exit code {process.returncode}): {error_msg}")
            
        stdout_lines = process.stdout.splitlines()
        
        # Filter out CLI warning logs and keep model content
        filtered_lines = []
        for line in stdout_lines:
            # Skip warning headers
            if line.startswith("Warning:") or "256-color support not detected" in line:
                continue
            if "Ripgrep is not available" in line or "Falling back to GrepTool" in line:
                continue
            filtered_lines.append(line)
            
        return "\n".join(filtered_lines).strip()

    except Exception as e:
        raise RuntimeError(f"Failed to query Gemini CLI: {str(e)}")
