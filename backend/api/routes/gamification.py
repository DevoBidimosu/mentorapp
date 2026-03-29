"""Gamification API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional

from backend.database.db import get_db
from backend.models.user import User
from backend.models.session import Badge, UserBadge

router = APIRouter()


class AwardXPRequest(BaseModel):
    user_id: str
    amount: int
    reason: str = ""


@router.get("/stats")
async def get_stats():
    """Demo stats endpoint — returns stub until auth middleware is wired."""
    return {
        "total_xp": 450, "level": 3, "streak_days": 5,
        "badges": ["First Build", "Stack Pusher"],
        "xp_breakdown": {"projects": 400, "reflections": 30, "streaks": 20},
    }


@router.get("/badges")
async def get_all_badges(db: AsyncSession = Depends(get_db)):
    """Return all badge definitions available in the system."""
    result = await db.execute(select(Badge))
    badges = result.scalars().all()
    if not badges:
        # Return badge catalog even if DB not yet seeded
        from backend.services.gamification_service import BADGE_DEFINITIONS
        return {"badges": BADGE_DEFINITIONS}
    return {
        "badges": [
            {
                "slug": b.slug, "name": b.name, "description": b.description,
                "xp_reward": b.xp_reward, "icon": b.icon,
            }
            for b in badges
        ]
    }


@router.get("/{user_id}/badges")
async def get_user_badges(user_id: str, db: AsyncSession = Depends(get_db)):
    """Return badges earned by a specific user."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    result = await db.execute(
        select(UserBadge).where(UserBadge.user_id == user_id)
    )
    user_badges = result.scalars().all()
    return {
        "user_id": user_id,
        "badges": [
            {
                "badge_id": ub.badge_id,
                "earned_at": ub.earned_at,
                "session_id": ub.session_id,
            }
            for ub in user_badges
        ],
        "count": len(user_badges),
    }


@router.get("/{user_id}/leaderboard-stats")
async def get_leaderboard_stats(user_id: str, db: AsyncSession = Depends(get_db)):
    """Return XP and streak data for leaderboard display."""
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user_id": user_id,
        "username": user.username,
        "total_xp": user.total_xp,
        "level": user.level,
        "streak_days": user.streak_days,
        "session_count": user.session_count,
        "total_focus_minutes": user.total_focus_minutes,
    }


@router.post("/award-xp")
async def award_xp(req: AwardXPRequest, db: AsyncSession = Depends(get_db)):
    """Manually award XP to a user (for testing or admin use)."""
    user = await db.get(User, req.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    result = user.add_xp(req.amount)
    await db.commit()
    return {
        "awarded": req.amount, "reason": req.reason,
        "new_total_xp": user.total_xp, "level": user.level,
        "leveled_up": result["leveled_up"],
    }
