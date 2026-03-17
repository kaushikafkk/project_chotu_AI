"""Tester Agent - writes and runs tests."""
from chotu.agents.base import BaseAgent

TESTER_SYSTEM = """You are a testing expert. Write comprehensive pytest tests.
Steps:
1. Read the code to be tested with read_file
2. Write tests covering: happy path, edge cases, error conditions
3. Save tests to test_<filename>.py using write_file
4. Run tests with run_tests tool
Use pytest, assert statements, and descriptive test names."""


class TesterAgent(BaseAgent):
    task_type = "test"

    def write_tests(self, target_file: str, context: str = "", project_path: str = ".") -> str:
        task = f"Write comprehensive pytest tests for {target_file} in project {project_path}"
        return self.run(task, context=context)

    def run_suite(self, project_path: str = ".") -> str:
        result = self.registry.run("run_tests", {"cwd": project_path})
        return str(result)
