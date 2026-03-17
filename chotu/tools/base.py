"""Base tool interface and registry."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Optional


@dataclass
class ToolResult:
    success: bool
    output: str
    error: Optional[str] = None

    def __str__(self):
        if self.success:
            return self.output
        return f"ERROR: {self.error}\n{self.output}"


class BaseTool(ABC):
    name: str = ""
    description: str = ""

    @abstractmethod
    def run(self, **kwargs) -> ToolResult:
        pass

    def to_dict(self) -> dict:
        return {"name": self.name, "description": self.description}


class ToolRegistry:
    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool):
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[BaseTool]:
        return self._tools.get(name)

    def run(self, name: str, kwargs: dict) -> ToolResult:
        tool = self.get(name)
        if not tool:
            return ToolResult(False, "", f"Unknown tool: {name}")
        try:
            return tool.run(**kwargs)
        except Exception as e:
            return ToolResult(False, "", str(e))

    def all_tools(self) -> list[BaseTool]:
        return list(self._tools.values())

    def descriptions(self) -> str:
        lines = []
        for t in self._tools.values():
            lines.append(f"- {t.name}: {t.description}")
        return "\n".join(lines)
