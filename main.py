"""AI Escape Room Studio — FastAPI Application"""
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import settings
from backend.models import GenerateGameRequest, ActionRequest, HintRequest, NPCInteractRequest
from backend.orchestrator import orchestrator, _is_demo_mode
from backend.game_state import game_state_manager

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

FRONTEND_DIST = Path(__file__).parent.parent / "frontend" / "dist"

app = FastAPI(
    title="AI Escape Room Studio",
    description="10-agent AI-powered escape room design and gameplay engine",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "model": settings.model, "demo_mode": _is_demo_mode()}


@app.post("/api/generate")
def generate_game(req: GenerateGameRequest):
    try:
        game_state_manager.cleanup_old_sessions()
        session = orchestrator.generate_game(req.setup.model_dump())
        return {
            "success": True,
            "game_id": session.game_id,
            "game_state": session.to_snapshot(),
            "opening_cinematic": session.game_data.get("opening_cinematic", ""),
            "backstory": session.game_data.get("backstory", ""),
        }
    except Exception as e:
        logger.error(f"Game generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/action")
def take_action(req: ActionRequest):
    try:
        session = game_state_manager.get_session(req.game_id)
        if not session:
            raise HTTPException(status_code=404, detail="Game session not found")
        result = orchestrator.process_action(session, req.action)
        result["game_state"] = session.to_snapshot()
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Action processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/hint")
def get_hint(req: HintRequest):
    try:
        session = game_state_manager.get_session(req.game_id)
        if not session:
            raise HTTPException(status_code=404, detail="Game session not found")
        result = orchestrator.get_hint(session, req.hint_level, req.puzzle_id)
        result["game_state"] = session.to_snapshot()
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Hint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/npc")
def interact_npc(req: NPCInteractRequest):
    try:
        session = game_state_manager.get_session(req.game_id)
        if not session:
            raise HTTPException(status_code=404, detail="Game session not found")
        result = orchestrator.interact_with_npc(session, req.npc_id, req.message)
        result["game_state"] = session.to_snapshot()
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"NPC interaction failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/state/{game_id}")
def get_state(game_id: str):
    session = game_state_manager.get_session(game_id)
    if not session:
        raise HTTPException(status_code=404, detail="Game session not found")
    return session.to_snapshot()


@app.get("/api/endings/{game_id}")
def get_endings(game_id: str):
    session = game_state_manager.get_session(game_id)
    if not session:
        raise HTTPException(status_code=404, detail="Game session not found")
    endings = session.game_data.get("endings", {})
    return {"endings": endings, "current_ending": session.ending_type}


if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        index = FRONTEND_DIST / "index.html"
        if index.exists():
            return FileResponse(str(index))
        return {"error": "Frontend not built. Run: cd frontend && npm run build"}
else:
    @app.get("/")
    def no_frontend():
        return {
            "message": "AI Escape Room Studio API is running.",
            "note": "Frontend not built. Run: cd frontend && npm run build",
            "api_docs": "/docs",
        }
