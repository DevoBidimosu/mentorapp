"""
MentorApp Configuration
========================
All settings loaded from environment variables with safe defaults.
AI provider: Groq (primary, free) → OpenRouter (fallback) → Mock (offline)
"""

from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    # ── App ─────────────────────────────────────────────
    APP_NAME: str = "MentorApp"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"

    # ── Database ────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./mentorapp.db"

    # ── AI Provider: Groq (PRIMARY — free tier) ─────────
    # Sign up free at https://console.groq.com
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"   # Best free Groq model
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"

    # ── AI Provider: OpenRouter (FALLBACK — free models) ─
    # Sign up free at https://openrouter.ai
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "meta-llama/llama-3.3-70b-instruct:free"
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    # ── AI Provider: Local (OPTIONAL — Ollama etc.) ─────
    LOCAL_AI_BASE_URL: str = ""          # e.g. http://localhost:11434/v1
    LOCAL_AI_MODEL: str = "llama3.2"

    # ── AI Routing ───────────────────────────────────────
    # Priority order: groq → openrouter → local → mock
    AI_PROVIDER_PRIORITY: List[str] = ["groq", "openrouter", "local"]
    MAX_TOKENS: int = 2048
    AI_TEMPERATURE: float = 0.7

    # ── CORS ────────────────────────────────────────────
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ── Focus Monitor ───────────────────────────────────
    DISTRACTION_THRESHOLD_SEC: int = 3
    ESCALATION_THRESHOLD: int = 3

    # ── Gamification ────────────────────────────────────
    XP_PROJECT_COMPLETE: int = 200
    XP_STRETCH_CONSTRAINT: int = 100
    XP_STREAK_RESTORE: int = 50
    XP_HELP_USER: int = 75
    XP_REFLECTION: int = 30

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
