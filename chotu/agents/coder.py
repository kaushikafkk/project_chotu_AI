"""Coder Agent - writes and edits code."""
from chotu.agents.base import BaseAgent

CODER_SYSTEM = """You are an expert software engineer. Write clean, production-quality code.
When writing files, use the write_file tool. When you need to read existing code, use read_file.
Follow these principles:
- Write idiomatic, well-structured code
- Add docstrings and comments where helpful
- Handle errors gracefully
- Use the existing code style if reading files first"""


class CoderAgent(BaseAgent):
    task_type = "code"

    def code(self, task: str, context: str = "", project_path: str = ".") -> str:
        full_task = f"Project path: {project_path}\n\nTask: {task}"
        return self.run(full_task, context=context)
