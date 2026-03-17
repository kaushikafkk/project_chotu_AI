"""Planner Agent - breaks tasks into subtasks."""
import json
import re
from chotu.agents.base import BaseAgent

PLANNER_SYSTEM = """You are a senior software engineering planner.
Break the user's task into 3-6 clear, actionable subtasks.
Respond ONLY with a JSON array of strings. Example:
["Create the database model", "Write the API endpoint", "Add input validation", "Write tests"]
No explanation, no markdown, just the JSON array."""


class PlannerAgent(BaseAgent):
    task_type = "plan"

    def plan(self, task: str, context: str = "") -> list[str]:
        """Return ordered list of subtasks."""
        from chotu.llm.client import ModelRouter
        router = ModelRouter()
        
        system = PLANNER_SYSTEM
        if context:
            system += f"\n\nProject context:\n{context[:2000]}"
        
        messages = [{"role": "user", "content": f"Task: {task}"}]
        response = router.route("plan", messages, system=system)
        
        # Parse JSON array
        try:
            # Remove markdown fences if present
            clean = re.sub(r"```json?|```", "", response).strip()
            tasks = json.loads(clean)
            if isinstance(tasks, list):
                return [str(t) for t in tasks]
        except Exception:
            pass
        
        # Fallback: split by newlines / numbers
        lines = [l.strip().lstrip("0123456789.-) ") for l in response.split("\n")]
        return [l for l in lines if len(l) > 5][:8]
