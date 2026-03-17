"""Git integration tools."""
import subprocess
from pathlib import Path
from chotu.tools.base import BaseTool, ToolResult


class GitStatusTool(BaseTool):
    name = "git_status"
    description = "Get git status of a repo. Args: cwd (str)"

    def run(self, cwd: str = ".", **_) -> ToolResult:
        try:
            r = subprocess.run("git status --short", shell=True, cwd=cwd,
                               capture_output=True, text=True, timeout=10)
            return ToolResult(r.returncode == 0, r.stdout + r.stderr)
        except Exception as e:
            return ToolResult(False, "", str(e))


class GitDiffTool(BaseTool):
    name = "git_diff"
    description = "Get git diff. Args: cwd (str)"

    def run(self, cwd: str = ".", **_) -> ToolResult:
        try:
            r = subprocess.run("git diff HEAD", shell=True, cwd=cwd,
                               capture_output=True, text=True, timeout=10)
            return ToolResult(True, r.stdout[:4000])
        except Exception as e:
            return ToolResult(False, "", str(e))


class GitCommitTool(BaseTool):
    name = "git_commit"
    description = "Stage all changes and commit. Args: message (str), cwd (str)"

    def run(self, message: str, cwd: str = ".", **_) -> ToolResult:
        try:
            subprocess.run("git add -A", shell=True, cwd=cwd, timeout=10)
            r = subprocess.run(
                f'git commit -m "{message}"',
                shell=True, cwd=cwd, capture_output=True, text=True, timeout=15,
            )
            return ToolResult(r.returncode == 0, r.stdout + r.stderr)
        except Exception as e:
            return ToolResult(False, "", str(e))
