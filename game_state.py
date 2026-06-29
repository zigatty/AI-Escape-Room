"""In-memory game state manager for all active escape room sessions."""
import uuid
import time
from typing import Optional
from copy import deepcopy


class GameSession:
    def __init__(self, game_data: dict, setup: dict):
        self.game_id = str(uuid.uuid4())
        self.game_data = deepcopy(game_data)
        self.setup = setup
        self.created_at = time.time()
        self.duration_seconds = setup.get("duration_minutes", 60) * 60

        # Runtime state
        self.current_room_id: str = game_data["starting_room_id"]
        self.inventory: list[str] = list(game_data.get("starting_items", []))
        self.solved_puzzles: list[str] = []
        self.discovered_clues: list[str] = []
        self.visited_rooms: list[str] = [game_data["starting_room_id"]]
        self.hint_usage: int = 0
        self.action_history: list[dict] = []
        self.npc_conversations: dict[str, list[str]] = {}
        self.achievements: list[str] = []
        self.is_complete: bool = False
        self.ending_type: Optional[str] = None

        # Unlocked rooms (rooms without locks are always accessible)
        self.unlocked_rooms: set[str] = set()
        for room in game_data.get("rooms", []):
            if not room.get("locked_by_puzzle"):
                self.unlocked_rooms.add(room["id"])

    def elapsed_seconds(self) -> int:
        return int(time.time() - self.created_at)

    def remaining_seconds(self) -> int:
        return max(0, self.duration_seconds - self.elapsed_seconds())

    def is_timed_out(self) -> bool:
        return self.remaining_seconds() <= 0

    def get_current_room(self) -> Optional[dict]:
        for room in self.game_data.get("rooms", []):
            if room["id"] == self.current_room_id:
                return room
        return None

    def get_room(self, room_id: str) -> Optional[dict]:
        for room in self.game_data.get("rooms", []):
            if room["id"] == room_id:
                return room
        return None

    def get_puzzle(self, puzzle_id: str) -> Optional[dict]:
        for puzzle in self.game_data.get("puzzles", []):
            if puzzle["id"] == puzzle_id:
                return puzzle
        return None

    def get_npc(self, npc_id: str) -> Optional[dict]:
        for npc in self.game_data.get("npcs", []):
            if npc["id"] == npc_id:
                return npc
        return None

    def get_npcs_in_room(self, room_id: str) -> list[dict]:
        return [n for n in self.game_data.get("npcs", []) if n["room_id"] == room_id]

    def get_puzzles_in_room(self, room_id: str) -> list[dict]:
        return [p for p in self.game_data.get("puzzles", []) if p["room_id"] == room_id]

    def solve_puzzle(self, puzzle_id: str) -> Optional[str]:
        if puzzle_id in self.solved_puzzles:
            return None
        puzzle = self.get_puzzle(puzzle_id)
        if not puzzle:
            return None
        self.solved_puzzles.append(puzzle_id)
        reward = puzzle.get("reward_item")
        if reward:
            self.inventory.append(reward)
        unlocks = puzzle.get("unlocks_room")
        if unlocks:
            self.unlocked_rooms.add(unlocks)
        return reward

    def move_to_room(self, room_id: str) -> bool:
        if room_id not in self.unlocked_rooms:
            return False
        self.current_room_id = room_id
        if room_id not in self.visited_rooms:
            self.visited_rooms.append(room_id)
        return True

    def add_to_inventory(self, item: str):
        if item not in self.inventory:
            self.inventory.append(item)

    def remove_from_inventory(self, item: str):
        if item in self.inventory:
            self.inventory.remove(item)

    def to_snapshot(self) -> dict:
        """Return frontend-safe snapshot (no puzzle solutions)."""
        current_room = self.get_current_room()
        npcs_here = self.get_npcs_in_room(self.current_room_id)
        puzzles_here = self.get_puzzles_in_room(self.current_room_id)

        safe_puzzles = []
        for p in puzzles_here:
            safe_puzzles.append({
                "id": p["id"],
                "name": p["name"],
                "type": p["type"],
                "description": p["description"],
                "flavor_text": p.get("flavor_text", ""),
                "is_solved": p["id"] in self.solved_puzzles,
                "required_items": p.get("required_items", []),
            })

        safe_npcs = []
        for n in npcs_here:
            safe_npcs.append({
                "id": n["id"],
                "name": n["name"],
                "description": n["description"],
                "initial_dialogue": n["initial_dialogue"],
            })

        return {
            "game_id": self.game_id,
            "current_room": {
                "id": current_room["id"] if current_room else "",
                "name": current_room["name"] if current_room else "",
                "description": current_room["description"] if current_room else "",
                "atmosphere": current_room.get("atmosphere", "") if current_room else "",
                "connections": current_room.get("connections", {}) if current_room else {},
                "objects": current_room.get("objects", []) if current_room else [],
            },
            "inventory": self.inventory,
            "solved_puzzles": self.solved_puzzles,
            "discovered_clues": self.discovered_clues,
            "visited_rooms": self.visited_rooms,
            "hint_usage": self.hint_usage,
            "achievements": self.achievements,
            "is_complete": self.is_complete,
            "ending_type": self.ending_type,
            "elapsed_seconds": self.elapsed_seconds(),
            "remaining_seconds": self.remaining_seconds(),
            "puzzles_in_room": safe_puzzles,
            "npcs_in_room": safe_npcs,
            "action_history": self.action_history[-20:],
            "game_title": self.game_data.get("title", ""),
            "mission_briefing": self.game_data.get("mission_briefing", ""),
            "win_condition": self.game_data.get("win_condition", ""),
            "total_rooms": len(self.game_data.get("rooms", [])),
            "total_puzzles": len(self.game_data.get("puzzles", [])),
            "total_npcs": len(self.game_data.get("npcs", [])),
            "available_npcs": [{
                "id": n["id"],
                "name": n["name"],
                "room_id": n["room_id"],
            } for n in self.game_data.get("npcs", [])],
        }


class GameStateManager:
    def __init__(self):
        self._sessions: dict[str, GameSession] = {}

    def create_session(self, game_data: dict, setup: dict) -> GameSession:
        session = GameSession(game_data, setup)
        self._sessions[session.game_id] = session
        return session

    def get_session(self, game_id: str) -> Optional[GameSession]:
        return self._sessions.get(game_id)

    def delete_session(self, game_id: str):
        self._sessions.pop(game_id, None)

    def cleanup_old_sessions(self, max_age_hours: int = 4):
        now = time.time()
        cutoff = now - (max_age_hours * 3600)
        stale = [gid for gid, s in self._sessions.items() if s.created_at < cutoff]
        for gid in stale:
            del self._sessions[gid]


game_state_manager = GameStateManager()
