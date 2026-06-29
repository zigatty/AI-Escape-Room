"""Entry point: AI Escape Room Studio backend."""
import uvicorn
from backend.config import settings

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=settings.app_port, reload=True)
