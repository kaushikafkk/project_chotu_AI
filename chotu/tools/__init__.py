from .base import BaseTool, ToolResult, ToolRegistry
from .file_tools import ReadFileTool, WriteFileTool, ListFilesTool, CreateDirectoryTool
from .terminal_tools import RunTerminalTool, RunTestsTool
from .git_tools import GitStatusTool, GitDiffTool, GitCommitTool


def build_default_registry() -> ToolRegistry:
    registry = ToolRegistry()
    for tool in [
        ReadFileTool(), WriteFileTool(), ListFilesTool(), CreateDirectoryTool(),
        RunTerminalTool(), RunTestsTool(),
        GitStatusTool(), GitDiffTool(), GitCommitTool(),
    ]:
        registry.register(tool)
    return registry
