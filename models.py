"""Pydantic models for AI Escape Room Studio."""
from pydantic import BaseModel
from typing import Optional


class GameSetup(BaseModel):
    theme: str = "Abandoned Space Station"
    difficulty: str = "Hard"
    num_players: int = 2
    duration_minutes: int = 60
    story_preference: str = "Thriller"


class GenerateGameRequest(BaseModel):
    setup: GameSetup


class ActionRequest(BaseModel):
    game_id: str
    action: str


class HintRequest(BaseModel):
    game_id: str
    hint_level: int = 1
    puzzle_id: Optional[str] = None


class NPCInteractRequest(BaseModel):
    game_id: str
    npc_id: str
    message: str
