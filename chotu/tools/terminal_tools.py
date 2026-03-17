"""Terminal execution tools."""
import subprocess
import shlex
from chotu.tools.base import BaseTool, ToolResult

BLOCKED_COMMANDS = {"rm -rf /", "dd if=", "mkfs", ":(){:|:&};:"}


class RunTerminalTool(BaseTool):
    name = "run_terminal"
    description = "Run a shell command. Args: command (str), cwd (str, optional)"

    def run(self, command: str, cwd: str = ".", timeout: int = 30, **_) -> ToolResult:
        # Safety check
        for blocked in BLOCKED_COMMANDS:
            if blocked in command:
                return ToolResult(False, "", f"Blocked dangerous command: {command}")
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            output = result.stdout + result.stderr
            return ToolResult(result.returncode == 0, output[:4000])
        except subprocess.TimeoutExpired:
            return ToolResult(False, "", f"Command timed out after {timeout}s")
        except Exception as e:
            return ToolResult(False, "", str(e))


class RunTestsTool(BaseTool):
    name = "run_tests"
    description = "Run pytest in a directory. Args: cwd (str), args (str, optional)"

    def run(self, cwd: str = ".", args: str = "-v --tb=short", **_) -> ToolResult:
        try:
            result = subprocess.run(
                f"python -m pytest {args}",
                shell=True,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=120,
            )
            output = result.stdout + result.stderr
            passed = "passed" in output
            return ToolResult(passed, output[:5000])
        except subprocess.TimeoutExpired:
            return ToolResult(False, "", "Tests timed out")
        except Exception as e:
            return ToolResult(False, "", str(e))
