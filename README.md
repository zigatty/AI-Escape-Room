# AI Escape Room Studio

A multi-agent AI platform that generates fully original escape rooms on demand. Every room, puzzle, NPC, and ending is created fresh — no templates, no pre-written content.

Built with a 10-agent AI system using the Anthropic API, FastAPI backend, and React frontend.

---

## Demo

Try the built-in demo without an API key: **AXIOM-7: Dead Signal** — an abandoned space station with 8 rooms, 7 interconnected puzzles, 4 NPCs, and 4 possible endings.

![AI Escape Room Studio](https://i.imgur.com/placeholder.png)

---

## How It Works

10 specialized agents run in sequence, each owning a specific layer of the game:

| Agent | Role |
|---|---|
| Game Director | Architects the overall structure and room layout |
| Story Writer | Builds narrative arcs, backstory, and character motivations |
| Level Design | Maps room connections, locks, and spatial flow |
| Visual Design | Renders environmental atmosphere and sensory detail |
| Puzzle Design | Engineers interconnected puzzle logic and solutions |
| NPC Agent | Creates character personalities, dialogue trees, and secrets |
| Sound & Atmosphere | Composes ambient tension and sensory descriptions |
| Game Balancing | Calibrates difficulty curve and pacing |
| Hint Master | Designs 4-level adaptive hint hierarchies per puzzle |
| Game Master | Powers the live game engine and processes player actions |

---

## Features

- **18 themes** — Space Station, Haunted Mansion, Cyberpunk Lab, Ancient Tomb, and more
- **3 difficulty levels** with adaptive puzzle complexity
- **Branching narrative** with multiple endings based on player choices
- **4-level hint system** — from subtle nudge to direct solution
- **NPC dialogue** with keyword-aware responses and secret reveals
- **Inventory system** with item pickup and use
- **Clue discovery** with a persistent clue log
- **Demo mode** — fully playable with no API key required

---

## Tech Stack

**Backend**
- Python / FastAPI
- Anthropic API (`claude-sonnet-4-6`)
- In-memory game state management
- Pydantic / pydantic-settings

**Frontend**
- React 18 + TypeScript
- Vite
- Tailwind CSS
- CRT/phosphor terminal aesthetic

---

## Getting Started

### Prerequisites
- Python 3.11+
- Node.js 18+
- Anthropic API key (optional — demo mode works without one)

### Backend

```bash
# Clone the repo
git clone https://github.com/your-username/ai-escape-room.git
cd ai-escape-room

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env (optional)

# Run
python run.py
```

Backend starts at `http://localhost:8004`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend starts at `http://localhost:5176`

Or visit `http://localhost:8004` directly — the backend serves the built frontend.

### Build frontend for production

```bash
cd frontend
npm run build
```

---

## Project Structure

```
ai-escape-room/
├── backend/
│   ├── agents/
│   │   ├── base_agent.py        # Abstract base class for all agents
│   │   ├── game_director.py     # Master architect agent
│   │   ├── story_writer.py
│   │   ├── level_design.py
│   │   ├── visual_design.py
│   │   ├── puzzle_design.py
│   │   ├── npc_agent.py
│   │   ├── sound_atmosphere.py
│   │   ├── game_balancing.py
│   │   ├── hint_master.py
│   │   └── game_master.py       # Live game engine agent
│   ├── config.py                # Settings via pydantic-settings
│   ├── models.py                # Pydantic request/response models
│   ├── demo_game.py             # AXIOM-7: Dead Signal (no API key needed)
│   ├── game_state.py            # Session management
│   ├── orchestrator.py          # Agent coordination layer
│   └── main.py                  # FastAPI app + endpoints
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── GameSetup.tsx
│       │   ├── LoadingGame.tsx
│       │   ├── OpeningCinematic.tsx
│       │   ├── GameRoom.tsx
│       │   └── GameOver.tsx
│       ├── App.tsx
│       ├── api.ts
│       ├── types.ts
│       └── index.css            # CRT terminal animations
├── run.py
├── requirements.txt
└── .env.example
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/generate` | Generate a new escape room |
| POST | `/api/action` | Process a player action |
| POST | `/api/hint` | Request a hint |
| POST | `/api/npc` | Interact with an NPC |
| GET | `/api/state/{game_id}` | Get current game state |
| GET | `/api/endings/{game_id}` | Get ending descriptions |

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `ANTHROPIC_API_KEY` | *(empty)* | API key — omit for demo mode |
| `APP_PORT` | `8004` | Backend port |
| `FRONTEND_URL` | `http://localhost:5176` | CORS origin for dev |
| `MODEL` | `claude-sonnet-4-6` | Anthropic model |

---

## License

MIT
