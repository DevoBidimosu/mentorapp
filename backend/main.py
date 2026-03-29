"""
MentorApp — Backend API
========================
Combined Maker Maker Mentor + Gamified Productivity App
FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
import logging

from backend.database.db import init_db
from backend.api.routes import users, skills, projects, mentor, quiz, character, sessions, gamification
from backend.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize DB and resources on startup."""
    logger.info("🚀 MentorApp starting up...")
    await init_db()
    logger.info("✅ Database initialized")
    yield
    logger.info("🛑 MentorApp shutting down...")


app = FastAPI(
    title="MentorApp API",
    description="Maker Maker Mentor + Gamified Productivity — unified backend",
    version="1.2.0",
    lifespan=lifespan,
)

# ── Middleware ──────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# ── Routers ─────────────────────────────────────────────────────────────────
app.include_router(users.router,        prefix="/api/users",        tags=["Users"])
app.include_router(skills.router,       prefix="/api/skills",       tags=["Skills"])
app.include_router(projects.router,     prefix="/api/projects",     tags=["Projects"])
app.include_router(mentor.router,       prefix="/api/mentor",       tags=["Mentor"])
app.include_router(quiz.router,         prefix="/api/quiz",         tags=["Quiz"])
app.include_router(character.router,    prefix="/api/character",    tags=["Character"])
app.include_router(sessions.router,     prefix="/api/sessions",     tags=["Sessions"])
app.include_router(gamification.router, prefix="/api/gamification", tags=["Gamification"])


@app.get("/health")
async def health_check():
    from backend.services.ai_router import ai_router
    return {
        "status": "ok",
        "version": "1.2.0",
        "app": "MentorApp",
        "ai": ai_router.status(),
    }
