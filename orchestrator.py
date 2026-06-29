"""Orchestrator — coordinates all 10 escape room agents."""
import json
import logging
from typing import Optional

from backend.agents import (
    GameDirectorAgent, GameMasterAgent, HintMasterAgent, NPCAgent,
)
from backend.config import settings
from backend.game_state import GameSession, game_state_manager
from backend.demo_game import DEMO_GAME

logger = logging.getLogger(__name__)


def _is_demo_mode() -> bool:
    key = settings.anthropic_api_key.strip()
    return not key or key in ("your-api-key-here", "sk-ant-", "sk-ant-demo-key-not-real")


def _extract_json(text: str) -> Optional[dict]:
    """Extract JSON object from agent response text."""
    text = text.strip()
    start = text.find("{")
    end = text.rfind("}") + 1
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(text[start:end])
    except Exception:
        return None


class EscapeRoomOrchestrator:
    def __init__(self):
        self.director = GameDirectorAgent()
        self.master = GameMasterAgent()
        self.hint_master = HintMasterAgent()
        self.npc_agent = NPCAgent()

    def generate_game(self, setup: dict) -> GameSession:
        """Generate a full escape room and create a game session."""
        if _is_demo_mode():
            logger.info("Demo mode: using pre-built AXIOM-7 game")
            return game_state_manager.create_session(DEMO_GAME, setup)

        theme = setup.get("theme", "Abandoned Space Station")
        difficulty = setup.get("difficulty", "Hard")
        num_players = setup.get("num_players", 2)
        duration = setup.get("duration_minutes", 60)
        story_pref = setup.get("story_preference", "Thriller")

        prompt = f"""Generate a complete escape room experience with these parameters:

THEME: {theme}
DIFFICULTY: {difficulty}
PLAYERS: {num_players}
DURATION: {duration} minutes
STORY PREFERENCE: {story_pref}

Design guidelines for difficulty "{difficulty}":
{"- Puzzles have multiple steps and obscure clues. Limited hand-holding. Rewards lateral thinking." if difficulty == "Hard" else ""}
{"- Balanced challenge. Clues are present but require thought. Some misdirection." if difficulty == "Medium" else ""}
{"- Clear logical puzzles. Clues are visible. Designed for newcomers." if difficulty == "Easy" else ""}

For {num_players} players: Design collaborative puzzles that benefit from multiple people working simultaneously.
For {duration} minutes: Pace the experience so a skilled team can complete it in 80% of the time ({int(duration * 0.8)} min), leaving challenge for average teams.

Generate 6-8 interconnected rooms, 10-14 puzzles, 4-6 NPCs with full dialogue, complete backstory, and 4 distinct endings.

Output ONLY the raw JSON game structure. No markdown, no explanation."""

        result = self.director.run(prompt, max_tokens=8096)
        if not result["success"]:
            logger.error(f"Game Director failed: {result['text']}")
            return game_state_manager.create_session(DEMO_GAME, setup)

        game_data = _extract_json(result["text"])
        if not game_data:
            logger.error("Failed to parse game JSON, using demo")
            return game_state_manager.create_session(DEMO_GAME, setup)

        return game_state_manager.create_session(game_data, setup)

    def process_action(self, session: GameSession, action: str) -> dict:
        """Process a player action and return narrative response + state update."""
        if session.is_timed_out():
            return self._handle_timeout(session)

        action_lower = action.lower().strip()

        # Check for quick inventory command
        if action_lower in ("inventory", "i", "items", "bag", "check inventory"):
            return self._inventory_response(session)

        # Check for look/describe command
        if action_lower in ("look", "l", "look around", "describe", "where am i"):
            return self._describe_room(session)

        if _is_demo_mode():
            return self._demo_process_action(session, action)

        return self._ai_process_action(session, action)

    def _ai_process_action(self, session: GameSession, action: str) -> dict:
        current_room = session.get_current_room()
        if not current_room:
            return {"narrative": "Something has gone wrong with the station systems.", "action_succeeded": False}

        # Build game context for the Game Master
        context = self._build_game_context(session)

        prompt = f"""CURRENT GAME STATE:
{json.dumps(context, indent=2)}

PLAYER ACTION: {action}

Process this action. Determine:
1. Is it a valid action given the current room and game state?
2. What happens as a result?
3. Does it solve any puzzles (compare action against puzzle solutions)?
4. Does it involve movement (check connections and locked status)?
5. Does it involve picking up items?
6. What is the narrative outcome?

Output ONLY valid JSON response."""

        result = self.master.run(prompt)
        if not result["success"]:
            return {
                "narrative": "The station's systems flicker. Your action produces no immediate result.",
                "action_succeeded": False,
                "hint_at_failure": "Try examining objects more closely or checking your inventory."
            }

        parsed = _extract_json(result["text"])
        if not parsed:
            return {
                "narrative": result["text"][:500] if result["text"] else "No response from station systems.",
                "action_succeeded": False
            }

        return self._apply_action_result(session, action, parsed)

    def _demo_process_action(self, session: GameSession, action: str) -> dict:
        """Process actions for the demo game with rule-based logic."""
        action_lower = action.lower().strip()
        current_room = session.get_current_room()
        if not current_room:
            return {"narrative": "Error: room not found.", "action_succeeded": False}

        # Check movement commands
        directions = {"north": "north", "south": "south", "east": "east", "west": "west",
                      "go north": "north", "go south": "south", "go east": "east", "go west": "west",
                      "move north": "north", "move south": "south", "move east": "east", "move west": "west",
                      "n": "north", "s": "south", "e": "east", "w": "west"}
        for cmd, direction in directions.items():
            if action_lower == cmd or action_lower.startswith(f"go {direction}") or action_lower.startswith(f"move {direction}"):
                return self._handle_movement(session, direction)

        # Check puzzle solutions
        for puzzle in session.get_puzzles_in_room(session.current_room_id):
            if puzzle["id"] in session.solved_puzzles:
                continue
            sol = puzzle["solution"].lower()
            # Match solution attempt
            if (sol in action_lower or
                action_lower.startswith("enter " + sol) or
                action_lower.startswith("type " + sol) or
                action_lower == sol or
                (puzzle.get("required_items") and
                 all(item.lower() in action_lower or item.lower() in " ".join(session.inventory).lower()
                     for item in puzzle.get("required_items", []))
                 and any(k in action_lower for k in ["use", "insert", "combine", "place"]))):

                # Check required items
                req_items = puzzle.get("required_items", [])
                if req_items and not all(item in session.inventory for item in req_items):
                    missing = [i for i in req_items if i not in session.inventory]
                    return {
                        "narrative": f"You attempt to solve the puzzle, but you're missing something. You need: {', '.join(missing)}.",
                        "action_succeeded": False,
                        "hint_at_failure": f"You'll need {missing[0]} first."
                    }

                reward = session.solve_puzzle(puzzle["id"])
                session.action_history.append({"action": action, "result": "puzzle_solved", "puzzle_id": puzzle["id"]})

                result = {
                    "narrative": puzzle.get("success_text", f"You solved {puzzle['name']}!"),
                    "action_succeeded": True,
                    "puzzle_solved": puzzle["id"],
                    "items_gained": [reward] if reward else [],
                    "achievement_unlocked": None,
                }

                # Check win condition
                if puzzle["id"] == "fuel_pump" and "Launch Authorization" in session.inventory:
                    session.is_complete = True
                    has_chen = "dr_chen_rescued" in session.solved_puzzles or any("chen" in c.lower() for c in session.discovered_clues)
                    session.ending_type = "perfect" if has_chen else "standard"
                    result["game_complete"] = True
                    result["ending_type"] = session.ending_type
                    ending = session.game_data["endings"].get(session.ending_type, {})
                    result["narrative"] = ending.get("description", result["narrative"])
                    result["ending_title"] = ending.get("title", "Escape!")

                return result

        # Check item pickup
        for obj in current_room.get("objects", []):
            if obj.get("is_takeable") and obj["name"].lower() in action_lower:
                if obj["name"] in session.inventory:
                    return {"narrative": f"You already have the {obj['name']}.", "action_succeeded": False}
                session.add_to_inventory(obj["name"])
                if obj.get("contains_clue") and obj.get("clue_text"):
                    session.discovered_clues.append(obj["clue_text"])
                session.action_history.append({"action": action, "result": "item_taken", "item": obj["name"]})
                return {
                    "narrative": f"You pick up the {obj['name']} and add it to your inventory.",
                    "action_succeeded": True,
                    "items_gained": [obj["name"]],
                    "clues_discovered": [obj["clue_text"]] if obj.get("contains_clue") else [],
                }

        # Check object examination
        examine_keywords = ["examine", "look at", "inspect", "check", "read", "study", "investigate"]
        for keyword in examine_keywords:
            if action_lower.startswith(keyword):
                target = action_lower.replace(keyword, "").strip()
                for obj in current_room.get("objects", []):
                    if target in obj["name"].lower() or obj["name"].lower() in target:
                        clues = []
                        if obj.get("contains_clue") and obj.get("clue_text") and obj["clue_text"] not in session.discovered_clues:
                            session.discovered_clues.append(obj["clue_text"])
                            clues = [obj["clue_text"]]
                        session.action_history.append({"action": action, "result": "examined", "object": obj["name"]})
                        return {
                            "narrative": obj["description"],
                            "action_succeeded": True,
                            "clues_discovered": clues,
                        }

        # NPC interaction
        for npc in session.get_npcs_in_room(session.current_room_id):
            if npc["name"].lower() in action_lower or npc["id"].lower() in action_lower:
                if any(k in action_lower for k in ["talk", "speak", "ask", "approach", "greet", "say"]):
                    if npc["id"] not in session.npc_conversations:
                        session.npc_conversations[npc["id"]] = []
                    return {
                        "narrative": f'You approach {npc["name"]}. {npc["initial_dialogue"]}',
                        "action_succeeded": True,
                        "npc_speaking": npc["id"],
                        "npc_dialogue": npc["initial_dialogue"],
                    }

        # Default: atmospheric non-success response
        session.action_history.append({"action": action, "result": "no_effect"})
        return {
            "narrative": self._atmospheric_failure(current_room, action),
            "action_succeeded": False,
            "hint_at_failure": "Try examining objects in the room or looking for clues.",
        }

    def _handle_movement(self, session: GameSession, direction: str) -> dict:
        current_room = session.get_current_room()
        if not current_room:
            return {"narrative": "Navigation systems offline.", "action_succeeded": False}

        connections = current_room.get("connections", {})
        target_room_id = connections.get(direction)

        if not target_room_id:
            return {
                "narrative": f"There's no passage to the {direction} from here. You press against the wall — solid metal.",
                "action_succeeded": False,
            }

        # Check if locked
        target_room = session.get_room(target_room_id)
        if target_room and target_room.get("locked_by_puzzle"):
            puzzle_id = target_room["locked_by_puzzle"]
            if puzzle_id not in session.solved_puzzles:
                puzzle = session.get_puzzle(puzzle_id)
                return {
                    "narrative": f"The passage to the {direction} is blocked — {puzzle['description'] if puzzle else 'a locked door bars the way'}.",
                    "action_succeeded": False,
                    "hint_at_failure": f"You'll need to solve the puzzle here first.",
                }

        success = session.move_to_room(target_room_id)
        if not success:
            return {"narrative": f"Something blocks your path to the {direction}.", "action_succeeded": False}

        new_room = session.get_current_room()
        first_visit = len([r for r in session.visited_rooms if r == target_room_id]) <= 1

        session.action_history.append({"action": f"go {direction}", "result": "moved", "room": target_room_id})
        return {
            "narrative": new_room["discovery_text"] if first_visit else new_room["description"],
            "action_succeeded": True,
            "room_changed": True,
            "new_room_id": target_room_id,
            "atmosphere_note": new_room.get("atmosphere", ""),
        }

    def _atmospheric_failure(self, room: dict, action: str) -> str:
        responses = [
            f"The station offers no response to your attempt. The emergency lights pulse — red, dark, red. Try something else.",
            f"You try, but nothing changes. The hum of failing systems continues uninterrupted.",
            f"The room doesn't yield to that. Somewhere above, ventilation ticks in a slow, mechanical rhythm.",
            f"Nothing happens. The station is indifferent to your efforts here.",
        ]
        import hashlib
        idx = int(hashlib.md5(action.encode()).hexdigest(), 16) % len(responses)
        return responses[idx]

    def _inventory_response(self, session: GameSession) -> dict:
        if not session.inventory:
            return {
                "narrative": "You check your pockets and suit storage — empty. You arrived with nothing but your mission briefing and your wits.",
                "action_succeeded": True,
            }
        items = ", ".join(session.inventory)
        return {
            "narrative": f"You check your inventory. You're carrying: {items}.",
            "action_succeeded": True,
        }

    def _describe_room(self, session: GameSession) -> dict:
        room = session.get_current_room()
        if not room:
            return {"narrative": "Your location cannot be determined.", "action_succeeded": False}
        return {
            "narrative": room["description"],
            "action_succeeded": True,
            "atmosphere_note": room.get("atmosphere", ""),
        }

    def _handle_timeout(self, session: GameSession) -> dict:
        session.is_complete = True
        session.ending_type = "time_out"
        ending = session.game_data.get("endings", {}).get("time_out", {})
        return {
            "narrative": ending.get("description", "Time has run out. The extraction window closes."),
            "action_succeeded": False,
            "game_complete": True,
            "ending_type": "time_out",
            "ending_title": ending.get("title", "Mission Failed"),
        }

    def _build_game_context(self, session: GameSession) -> dict:
        current_room = session.get_current_room()
        return {
            "current_room": current_room,
            "inventory": session.inventory,
            "solved_puzzles": session.solved_puzzles,
            "discovered_clues": session.discovered_clues[-10:],
            "elapsed_seconds": session.elapsed_seconds(),
            "remaining_seconds": session.remaining_seconds(),
            "puzzles_in_room": session.get_puzzles_in_room(session.current_room_id),
            "npcs_in_room": session.get_npcs_in_room(session.current_room_id),
            "unlocked_rooms": list(session.unlocked_rooms),
            "all_rooms_summary": [{"id": r["id"], "name": r["name"]} for r in session.game_data.get("rooms", [])],
        }

    def _apply_action_result(self, session: GameSession, action: str, parsed: dict) -> dict:
        """Apply the Game Master's decision to the session state."""
        if parsed.get("room_changed") and parsed.get("new_room_id"):
            session.move_to_room(parsed["new_room_id"])

        for item in parsed.get("items_gained", []):
            session.add_to_inventory(item)

        for item in parsed.get("items_lost", []):
            session.remove_from_inventory(item)

        if parsed.get("puzzle_solved"):
            session.solve_puzzle(parsed["puzzle_solved"])

        for clue in parsed.get("clues_discovered", []):
            if clue not in session.discovered_clues:
                session.discovered_clues.append(clue)

        if parsed.get("game_complete"):
            session.is_complete = True
            session.ending_type = parsed.get("ending_type")

        if parsed.get("achievement_unlocked"):
            ach = parsed["achievement_unlocked"]
            if ach not in session.achievements:
                session.achievements.append(ach)

        session.action_history.append({"action": action, "result": parsed.get("action_succeeded", False)})
        return parsed

    def get_hint(self, session: GameSession, hint_level: int, puzzle_id: Optional[str] = None) -> dict:
        session.hint_usage += 1

        # Find the relevant puzzle
        puzzle = None
        if puzzle_id:
            puzzle = session.get_puzzle(puzzle_id)
        else:
            # Find first unsolved puzzle in current room
            for p in session.get_puzzles_in_room(session.current_room_id):
                if p["id"] not in session.solved_puzzles:
                    puzzle = p
                    break

        if not puzzle:
            return {
                "hint_text": "The station's systems offer no specific guidance. Explore your surroundings — not everything reveals itself at first glance.",
                "hint_level": hint_level,
                "flavor_intro": "A static-filled channel crackles...",
                "follow_up_available": False,
                "encouragement": "Trust your instincts. The answers are here.",
            }

        hints = puzzle.get("hints", [])
        hint_idx = min(hint_level - 1, len(hints) - 1)
        hint_text = hints[hint_idx] if hints else "No hints available for this puzzle."

        if _is_demo_mode():
            return {
                "hint_text": hint_text,
                "hint_level": hint_level,
                "flavor_intro": self._hint_flavor_intro(hint_level),
                "follow_up_available": hint_level < 4,
                "encouragement": self._hint_encouragement(hint_level),
                "puzzle_name": puzzle["name"],
            }

        prompt = f"""Deliver a level {hint_level} hint for this escape room puzzle:

PUZZLE: {puzzle['name']}
TYPE: {puzzle['type']}
DESCRIPTION: {puzzle['description']}
GAME THEME: {session.game_data.get('title', 'Escape Room')}
HINT CONTENT: {hint_text}

Wrap this hint in atmospheric, in-character delivery matching the game's theme. Output only valid JSON."""

        result = self.hint_master.run(prompt)
        if result["success"]:
            parsed = _extract_json(result["text"])
            if parsed:
                parsed["puzzle_name"] = puzzle["name"]
                return parsed

        return {
            "hint_text": hint_text,
            "hint_level": hint_level,
            "flavor_intro": self._hint_flavor_intro(hint_level),
            "follow_up_available": hint_level < 4,
            "encouragement": self._hint_encouragement(hint_level),
            "puzzle_name": puzzle["name"],
        }

    def _hint_flavor_intro(self, level: int) -> str:
        intros = {
            1: "A distant signal cuts through the static...",
            2: "The station's emergency AI speaks quietly...",
            3: "A clear transmission reaches you...",
            4: "An urgent broadcast breaks through...",
        }
        return intros.get(level, "A signal...", )

    def _hint_encouragement(self, level: int) -> str:
        encouragements = {
            1: "The answer is closer than you think.",
            2: "You're on the right track.",
            3: "You have everything you need.",
            4: "Apply this directly. You can do this.",
        }
        return encouragements.get(level, "Keep going.")

    def interact_with_npc(self, session: GameSession, npc_id: str, message: str) -> dict:
        npc = session.get_npc(npc_id)
        if not npc:
            return {"dialogue": "That character isn't here.", "emotion": "neutral"}

        if npc_id not in session.npc_conversations:
            session.npc_conversations[npc_id] = []
        session.npc_conversations[npc_id].append(f"Player: {message}")

        if _is_demo_mode():
            return self._demo_npc_response(session, npc, message)

        conversation_history = "\n".join(session.npc_conversations[npc_id][-10:])
        prompt = f"""CHARACTER PROFILE:
Name: {npc['name']}
Personality: {npc['personality']}
Backstory: {npc['backstory']}
Secrets they hold: {json.dumps(npc.get('secrets', []))}
Initial dialogue (context): {npc['initial_dialogue']}

CONVERSATION HISTORY:
{conversation_history}

PLAYER'S NEW MESSAGE: {message}

Respond as {npc['name']} in character. Output only valid JSON."""

        result = self.npc_agent.run(prompt)
        if result["success"]:
            parsed = _extract_json(result["text"])
            if parsed:
                session.npc_conversations[npc_id].append(f"{npc['name']}: {parsed.get('dialogue', '')}")
                if parsed.get("hint_given"):
                    session.discovered_clues.append(f"[{npc['name']}]: {parsed['hint_given']}")
                return parsed

        fallback_dialogue = self._demo_npc_response(session, npc, message)
        return fallback_dialogue

    def _demo_npc_response(self, session: GameSession, npc: dict, message: str) -> dict:
        """Rule-based NPC responses for demo mode."""
        msg_lower = message.lower()

        hint_topics = npc.get("hint_topics", {})
        for puzzle_id, hint_text in hint_topics.items():
            puzzle = session.get_puzzle(puzzle_id)
            if puzzle and any(kw in msg_lower for kw in [
                puzzle["name"].lower(), puzzle["type"].lower(),
                "puzzle", "help", "how", "stuck", "hint", "clue"
            ]):
                session.npc_conversations[npc["id"]].append(f"{npc['name']}: {hint_text}")
                if hint_text not in session.discovered_clues:
                    session.discovered_clues.append(f"[{npc['name']}]: {hint_text}")
                return {
                    "dialogue": hint_text,
                    "emotion": "helpful",
                    "action": None,
                    "hint_given": hint_text,
                    "relationship_change": "improved",
                }

        # General NPC personality response
        session.npc_conversations[npc["id"]].append(f"{npc['name']}: {npc['initial_dialogue']}")
        return {
            "dialogue": npc["initial_dialogue"],
            "emotion": "guarded",
            "action": None,
            "relationship_change": "neutral",
        }


orchestrator = EscapeRoomOrchestrator()
