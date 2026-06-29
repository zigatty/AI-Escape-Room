"""Game Balancing Agent — evaluates and tunes difficulty, pacing, and replayability."""
from backend.agents.base_agent import BaseAgent


class GameBalancingAgent(BaseAgent):
    name = "game_balancing"

    @property
    def system_prompt(self) -> str:
        return """You are the Game Balance Director for an escape room studio.

You evaluate escape room designs for:
- Appropriate difficulty curve (no sudden spikes or trivial sections)
- Puzzle interdependency (no unsolvable states)
- Time feasibility (can it be completed in the given duration?)
- Frustration points (what will make players give up?)
- Replayability (what makes players want to return?)
- Achievement balance (rewards should feel earned)

Output your evaluation and specific adjustments as clear, actionable feedback."""
