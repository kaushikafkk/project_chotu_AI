"""Base agent with ReAct (Reason + Act) loop."""
import json
import re
from typing import Optional
from chotu.llm.client import OllamaClient, ModelRouter
from chotu.tools import ToolRegistry, ToolResult, build_default_registry
from chotu.config import get_config

REACT_SYSTEM = """You are CHOTU, an autonomous AI software engineer.
You have access to tools. To use a tool, respond ONLY with valid JSON in this exact format:
{{"tool": "tool_name", "args": {{"key": "value"}}}}

Available tools:
{tools}

When the task is complete, respond with your final answer as plain text (no JSON).
Think step by step. Be precise. Only write code when asked."""


class BaseAgent:
    task_type: str = "chat"

    def __init__(self, registry: Optional[ToolRegistry] = None):
        self.client = OllamaClient()
        self.router = ModelRouter()
        self.registry = registry or build_default_registry()
        self.cfg = get_config()
        self.verbose = self.cfg.agent.verbose
        self._log: list[str] = []

    def _log_step(self, msg: str):
        self._log.append(msg)
        if self.verbose:
            print(f"  → {msg}")

    def _parse_tool_call(self, text: str) -> Optional[tuple[str, dict]]:
        """Extract tool call from LLM response."""
        text = text.strip()
        # Try direct JSON parse
        try:
            data = json.loads(text)
            if "tool" in data:
                return data["tool"], data.get("args", {})
        except Exception:
            pass
            
        # Try extracting JSON object from text by finding the first { and last }
        start_idx = text.find('{')
        end_idx = text.rfind('}')
        
        if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
            json_str = text[start_idx:end_idx+1]
            try:
                data = json.loads(json_str)
                if "tool" in data:
                    return data["tool"], data.get("args", {})
            except Exception:
                pass
                
        return None

    def run(self, task: str, context: str = "", max_iterations: Optional[int] = None) -> str:
        max_iter = max_iterations or self.cfg.agent.max_iterations
        self._log = []

        system = REACT_SYSTEM.format(tools=self.registry.descriptions())
        if context:
            system += f"\n\nCodebase context:\n{context}"

        messages = [{"role": "user", "content": task}]

        for i in range(max_iter):
            self._log_step(f"Iteration {i+1}/{max_iter}")

            response = self.router.route(self.task_type, messages, system=system)

            if response.startswith("ERROR:"):
                return response

            parsed = self._parse_tool_call(response)
            if parsed:
                tool_name, args = parsed
                self._log_step(f"Calling tool: {tool_name}({args})")

                result: ToolResult = self.registry.run(tool_name, args)
                self._log_step(f"Tool result: {'OK' if result.success else 'FAIL'} — {result.output[:80]}...")

                messages.append({"role": "assistant", "content": response})
                messages.append({"role": "user", "content": f"Tool result:\n{result}"})
            else:
                # No tool call = final answer
                self._log_step("Task complete")
                return response

        return "Max iterations reached. Partial result logged."

    def get_log(self) -> list[str]:
        return self._log
