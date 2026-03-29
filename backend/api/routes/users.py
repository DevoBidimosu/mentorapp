"""Users API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional
import uuid

from backend.database.db import get_db
from backend.models.user import User
from backend.services.skill_service import build_skill_graph_summary

router = APIRouter()


class CreateUserRequest(BaseModel):
    username: str
    email: str
    learning_style: str = "project-first"
    current_focus: Optional[str] = None


@router.get("/me")
async def get_current_user():
    """Demo user endpoint — returns stub until auth is implemented."""
    return {
        "id": "demo-user", "username": "builder",
        "level": 3, "total_xp": 450, "xp_to_next": 1000,
        "streak_days": 5, "session_count": 12,
        "learning_style": "project-first", "current_focus": "web dev",
        "character_stage": 1, "character_mood": "neutral",
        "total_focus_minutes": 360.0,
    }


@router.get("/{user_id}")
async def get_user(user_id: str, db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": user.id, "username": user.username, "email": user.email,
        "level": user.level, "total_xp": user.total_xp,
        "xp_to_next": user.xp_to_next_level,
        "streak_days": user.streak_days, "session_count": user.session_count,
        "learning_style": user.learning_style,
        "current_focus": user.current_focus,
        "character_stage": user.character_stage,
        "character_mood": user.character_mood,
        "total_focus_minutes": user.total_focus_minutes,
    }


@router.get("/{user_id}/stats")
async def get_user_stats(user_id: str, db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    skill_summary = await build_skill_graph_summary(user_id, db)
    return {
        "xp": user.total_xp, "level": user.level,
        "streak_days": user.streak_days, "session_count": user.session_count,
        "total_focus_minutes": user.total_focus_minutes,
        "avg_focus_interval_min": user.avg_focus_interval_min,
        "skill_summary": skill_summary,
    }


@router.post("/")
async def create_user(req: CreateUserRequest, db: AsyncSession = Depends(get_db)):
    user = User(
        id=str(uuid.uuid4()),
        username=req.username,
        email=req.email,
        learning_style=req.learning_style,
        current_focus=req.current_focus,
    )
    db.add(user)
    await db.commit()
    return {"status": "created", "user_id": user.id, "username": user.username}
