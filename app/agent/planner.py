import json
from typing import List, Dict, Any, Optional
from app.services.ollama_client import OllamaClient

class AgentPlanner:
    PLAN_PROMPT = """You are a planning module for ZENO AI.
Analyze the user goal and respond ONLY with a JSON array of 2 to 5 actionable steps.
Each item in the array must be an object with:
"step": integer (1 to 5),
"title": short action title,
"description": brief description of the task.

Do not output any explanation or markdown outside the valid JSON array."""

    @classmethod
    async def create_plan(cls, goal: str) -> List[Dict[str, Any]]:
        messages = [
            {"role": "system", "content": cls.PLAN_PROMPT},
            {"role": "user", "content": f"Create a step-by-step plan for: {goal}"}
        ]
        try:
            resp = await OllamaClient.chat(
                messages=messages,
                temperature=0.2,
                num_predict=512,
                format_type="json"
            )
            content = resp.get("message", {}).get("content", "").strip()
            parsed = json.loads(content)
            if isinstance(parsed, dict) and "steps" in parsed:
                parsed = parsed["steps"]
            if isinstance(parsed, list) and len(parsed) >= 1:
                return parsed[:5]
        except Exception:
            pass

        return [
            {"step": 1, "title": "Analyze Requirements", "description": f"Define prerequisites and target outcomes for '{goal[:40]}'."},
            {"step": 2, "title": "Execute Core Milestones", "description": "Implement essential components sequentially."},
            {"step": 3, "title": "Verify and Finalize", "description": "Validate results and confirm success criteria."}
        ]
