"""Refactor Agent - improves code quality."""
from chotu.agents.base import BaseAgent

REFACTOR_SYSTEM = """You are a code quality expert. Improve code without changing behavior.
Look for: duplicate code, long functions, unclear names, missing type hints, poor structure.
Always read the file first, then write the improved version."""


class RefactorAgent(BaseAgent):
    task_type = "refactor"

    def refactor(self, target_file: str, context: str = "") -> str:
        task = f"Refactor {target_file} to improve code quality while preserving all behavior."
        return self.run(task, context=context)
