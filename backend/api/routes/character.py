"""Character API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.db import get_db
from backend.models.user import User
from backend.services.behavior_tracker import get_avatar_reaction

router = APIRouter()

STAGE_NAMES = {
    1: "The Apprentice",
    2: "The Journeyman",
    3: "The Craftsman",
    4: "The Architect",
    5: "The Grandmaster",
}

STAGE_COLORS = {
    1: "#00D2FF",   # cyan
    2: "#7B61FF",   # violet
    3: "#FF8C00",   # amber
    4: "#FF3B5C",   # red
    5: "#9B00FF",   # deep purple
}


@router.get("/{user_id}")
async def get_character(user_id: str, db: AsyncSession = Depends(get_db)):
    """Return character stage and evolution status for a user."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    stage = user.character_stage or 1
    return {
        "user_id": user_id,
        "stage": stage,
        "name": STAGE_NAMES.get(stage, "The Apprentice"),
        "color": STAGE_COLORS.get(stage, "#00D2FF"),
        "mood": user.character_mood or "neutral",
        "level": user.level,
        "unlocked_animations": _get_animations(stage),
        "next_stage_at_level": (stage * 5) + 1,
    }


@router.post("/{user_id}/react")
async def character_react(
    user_id: str,
    consecutive: int = 0,
    event_type: str = "mouse_exit",
    db: AsyncSession = Depends(get_db),
):
    """Get avatar reaction for a distraction event."""
    reaction = get_avatar_reaction(
        consecutive_distractions=consecutive,
        distraction_type=event_type,
    )
    # Update user mood to match reaction severity
    user = await db.get(User, user_id)
    if user:
        if reaction["severity"] >= 4:
            user.character_mood = "threatening"
        elif reaction["severity"] >= 2:
            user.character_mood = "focused"
        else:
            user.character_mood = "neutral"
        await db.commit()
    return {"avatar_reaction": reaction}


def _get_animations(stage: int) -> list[str]:
    base = ["idle", "glance", "stare"]
    extras = {
        2: ["stare_intense"],
        3: ["stare_intense", "blade_sharpen"],
        4: ["stare_intense", "blade_sharpen", "doom_approach"],
        5: ["stare_intense", "blade_sharpen", "doom_approach", "proud", "disappointed"],
    }
    return base + extras.get(stage, [])
