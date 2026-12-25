from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings

from app.api.v1.endpoints.admin import router as admin_router
from app.api.v1.endpoints.teams import router as teams_router
from app.api.v1.endpoints.players import router as players_router
from app.api.v1.endpoints.matches import router as matches_router
from app.api.v1.endpoints.innings import router as innings_router
from app.api.v1.endpoints.deliveries import router as deliveries_router
from app.api.v1.endpoints.scoreboard import router as scoreboard_router
from app.api.v1.endpoints.websocket import router as websocket_router
from app.api.v1.endpoints.simulator import router as simulator_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.ai_chat import router as ai_chat_router
from app.api.v1.endpoints.predictions import router as predictions_router
from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.ai_commentary import (
    router as ai_commentary_router
)


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Live Cricket Match Centre with AI"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://frontend-chi-two-2sx9zfvhlp.vercel.app",
        "https://frontend-f0egegnxc2-aarya-s-projects8.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(auth_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(teams_router, prefix="/api/v1")
app.include_router(players_router, prefix="/api/v1")
app.include_router(matches_router, prefix="/api/v1")
app.include_router(innings_router, prefix="/api/v1")
app.include_router(deliveries_router, prefix="/api/v1")
app.include_router(scoreboard_router, prefix="/api/v1")
app.include_router(websocket_router, prefix="/api/v1")
app.include_router(simulator_router, prefix="/api/v1")
app.include_router(ai_chat_router, prefix="/api/v1")
app.include_router(predictions_router, prefix="/api/v1")
app.include_router(chat_router, prefix="/api/v1")
app.include_router(
    ai_commentary_router,
    prefix="/api/v1"
)

@app.get("/")
async def root():
    return {
        "message": "Welcome to Krikbuzz Live",
        "status": "running"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy"
    }
