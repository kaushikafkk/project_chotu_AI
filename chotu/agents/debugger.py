"""Debugger Agent - analyzes and fixes errors."""
from chotu.agents.base import BaseAgent

DEBUGGER_SYSTEM = """You are an expert debugger. Analyze error messages, find root causes, and fix them.
Steps:
1. Read the error and identify the file/line
2. Read the relevant file(s) with read_file
3. Understand what went wrong
4. Write the fix with write_file
5. Verify the fix makes sense
Be surgical - change only what is broken."""


class DebuggerAgent(BaseAgent):
    task_type = "debug"

    def debug(self, error: str, context: str = "", project_path: str = ".") -> str:
        task = f"Fix this error in project at {project_path}:\n\n{error}"
        return self.run(task, context=context)
