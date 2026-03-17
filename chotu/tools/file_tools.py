"""File system tools."""
import os
import shutil
from pathlib import Path
from chotu.tools.base import BaseTool, ToolResult


class ReadFileTool(BaseTool):
    name = "read_file"
    description = "Read contents of a file. Args: path (str)"

    def run(self, path: str, **_) -> ToolResult:
        try:
            p = Path(path)
            if not p.exists():
                return ToolResult(False, "", f"File not found: {path}")
            content = p.read_text(encoding="utf-8", errors="replace")
            return ToolResult(True, content)
        except Exception as e:
            return ToolResult(False, "", str(e))


class WriteFileTool(BaseTool):
    name = "write_file"
    description = "Write content to a file (creates dirs if needed). Args: path (str), content (str)"

    def run(self, path: str, content: str, **_) -> ToolResult:
        try:
            p = Path(path)
            p.parent.mkdir(parents=True, exist_ok=True)
            # Backup existing file
            if p.exists():
                backup = p.with_suffix(p.suffix + ".bak")
                shutil.copy2(p, backup)
            p.write_text(content, encoding="utf-8")
            return ToolResult(True, f"Written {len(content)} chars to {path}")
        except Exception as e:
            return ToolResult(False, "", str(e))


class ListFilesTool(BaseTool):
    name = "list_files"
    description = "List files in a directory. Args: path (str), pattern (str, optional)"

    IGNORE = {".git", "__pycache__", "node_modules", ".venv", "venv", ".env",
               "dist", "build", ".mypy_cache", ".pytest_cache", "*.pyc"}

    def run(self, path: str = ".", pattern: str = "**/*", **_) -> ToolResult:
        try:
            p = Path(path)
            files = []
            for f in sorted(p.glob(pattern)):
                if f.is_file() and not any(ig in str(f) for ig in self.IGNORE):
                    files.append(str(f.relative_to(p)))
            return ToolResult(True, "\n".join(files[:200]))
        except Exception as e:
            return ToolResult(False, "", str(e))


class CreateDirectoryTool(BaseTool):
    name = "create_directory"
    description = "Create a directory. Args: path (str)"

    def run(self, path: str, **_) -> ToolResult:
        try:
            Path(path).mkdir(parents=True, exist_ok=True)
            return ToolResult(True, f"Directory created: {path}")
        except Exception as e:
            return ToolResult(False, "", str(e))
