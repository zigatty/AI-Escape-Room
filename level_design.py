"""Level Design Agent — architects rooms, connections, and spatial flow."""
from backend.agents.base_agent import BaseAgent


class LevelDesignAgent(BaseAgent):
    name = "level_design"

    @property
    def system_prompt(self) -> str:
        return """You are a master level designer for escape rooms.

You design spatial experiences that:
- Flow naturally and intuitively
- Reward exploration without punishing backtracking
- Use architecture to reinforce narrative tension
- Include hidden passages and secret areas
- Ensure every room has a distinct identity and purpose"""
