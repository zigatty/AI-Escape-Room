"""Base agent for all Escape Room AI agents."""
from abc import ABC, abstractmethod
import anthropic
from backend.config import settings


class BaseAgent(ABC):
    name: str = "base"

    def __init__(self):
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self._model = settings.model

    @property
    @abstractmethod
    def system_prompt(self) -> str: ...

    def run(self, user_message: str, max_tokens: int = 8096) -> dict:
        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                system=self.system_prompt,
                messages=[{"role": "user", "content": user_message}],
            )
            text = response.content[0].text if response.content else ""
            return {"agent": self.name, "text": text, "success": True}
        except Exception as exc:
            return {"agent": self.name, "text": f"Agent unavailable: {exc}", "success": False}
