"""
Gamification Service
=====================
Manages XP, badges, streaks, and the character evolution system.
Badge conditions are data-driven and checked after every session end.
"""

import logging
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from backend.config import settings
from backend.models.user import User
from backend.models.session import Badge, UserBadge, StudySession, Project

logger = logging.getLogger(__name__)

# ── Badge definitions (seeded to DB on first run) ──────────────────────────

BADGE_DEFINITIONS = [
    {
        "slug": "first_build",
        "name": "First Build",
        "description": "Complete your first project.",
        "condition": {"type": "project_count", "threshold": 1},
        "xp_reward": 50,
        "icon": "🏗️",
    },
    {
        "slug": "stack_pusher",
        "name": "Stack Pusher",
        "description": "Complete a project using a skill you had never practiced before.",
        "condition": {"type": "new_skill_used", "threshold": 1},
        "xp_reward": 75,
        "icon": "📦",
    },
    {
        "slug": "constraint_crusher",
        "name": "Constraint Crusher",
        "description": "Complete 5 projects that had a twist constraint.",
        "condition": {"type": "constrained_projects", "threshold": 5},
        "xp_reward": 100,
        "icon": "⛓️",
    },
    {
        "slug": "the_archivist",
        "name": "The Archivist",
        "description": "Write session reflections in 10 sessions.",
        "condition": {"type": "reflections", "threshold": 10},
        "xp_reward": 80,
        "icon": "📜",
    },
    {
        "slug": "focus_machine",
        "name": "Focus Machine",
        "description": "Complete a 60+ minute session with a focus score above 90%.",
        "condition": {"type": "focus_score", "min_duration_min": 60, "min_score": 0.9},
        "xp_reward": 120,
        "icon": "🎯",
    },
    {
        "slug": "streak_7",
        "name": "Week Warrior",
        "description": "Maintain a 7-day activity streak.",
        "condition": {"type": "streak", "threshold": 7},
        "xp_reward": 150,
        "icon": "🔥",
    },
    {
        "slug": "quiz_master",
        "name": "Quiz Master",
        "description": "Score 100% on a quiz with 5+ questions.",
        "condition": {"type": "perfect_quiz", "min_questions": 5},
        "xp_reward": 100,
        "icon": "🧠",
    },
    {
        "slug": "stretch_seeker",
        "name": "Stretch Seeker",
        "description": "Complete 3 stretch-difficulty projects.",
        "condition": {"type": "stretch_projects", "threshold": 3},
        "xp_reward": 200,
        "icon": "🚀",
    },
    {
        "slug": "maker_maker",
        "name": "Maker Maker",
        "description": "Unlock all core domain badges.",
        "condition": {"type": "all_core_badges"},
        "xp_reward": 500,
        "icon": "⭐",
    },
]

CORE_BADGE_SLUGS = [
    "first_build", "stack_pusher", "constraint_crusher",
    "focus_machine", "quiz_master", "stretch_seeker",
]


async def seed_badges(db: AsyncSession):
    """Seed badge definitions on first run (idempotent)."""
    for defn in BADGE_DEFINITIONS:
        existing = await db.execute(select(Badge).where(Badge.slug == defn["slug"]))
        if not existing.scalar_one_or_none():
            db.add(Badge(**defn))
    await db.commit()
    logger.info("✅ Badges seeded")


async def award_session_xp(
    user: User,
    session: StudySession,
    db: AsyncSession,
) -> dict:
    """
    Calculate and award XP after a session ends.
    Returns {xp_earned, badges_unlocked, leveled_up}.
    """
    xp = 0
    reasons = []

    # Project completion
    if session.project_id:
        project = await db.get(Project, session.project_id)
        if project and project.status == "complete":
            xp += settings.XP_PROJECT_COMPLETE
            reasons.append(f"+{settings.XP_PROJECT_COMPLETE} Project complete")

            if project.difficulty == "stretch":
                xp += settings.XP_STRETCH_CONSTRAINT
                reasons.append(f"+{settings.XP_STRETCH_CONSTRAINT} Stretch difficulty")

    # Reflection bonus
    if session.reflection_text and len(session.reflection_text) > 50:
        xp += settings.XP_REFLECTION
        reasons.append(f"+{settings.XP_REFLECTION} Reflection written")

    # Focus bonus (>80% focus score)
    if session.focus_score and session.focus_score >= 0.80:
        focus_bonus = int(50 * session.focus_score)
        xp += focus_bonus
        reasons.append(f"+{focus_bonus} Focus bonus ({session.focus_score:.0%})")

    # Streak restore
    yesterday = datetime.utcnow() - timedelta(days=1)
    if user.last_session_date and user.last_session_date >= yesterday:
        if user.streak_days > 0:
            # Already on a streak — maintain it
            user.streak_days += 1
        else:
            user.streak_days = 1
    else:
        user.streak_days = 1  # reset streak

    if user.streak_days > 1:
        streak_bonus = min(100, user.streak_days * 10)
        xp += streak_bonus
        reasons.append(f"+{streak_bonus} {user.streak_days}-day streak")

    user.last_session_date = datetime.utcnow()
    session.xp_earned = xp

    # Apply XP and handle level-up
    level_result = user.add_xp(xp)

    # Check badge eligibility
    unlocked = await _check_badges(user, session, db)
    session.badges_unlocked = [b["slug"] for b in unlocked]

    await db.commit()

    return {
        "xp_earned": xp,
        "xp_reasons": reasons,
        "leveled_up": level_result["leveled_up"],
        "new_level": level_result["new_level"],
        "badges_unlocked": unlocked,
        "streak_days": user.streak_days,
    }


async def _check_badges(user: User, session: StudySession, db: AsyncSession) -> list[dict]:
    """Check all badge conditions and award newly earned badges."""
    unlocked = []

    # Get all badges and already-earned ones
    all_badges_result = await db.execute(select(Badge))
    all_badges = all_badges_result.scalars().all()

    earned_result = await db.execute(
        select(UserBadge.badge_id).where(UserBadge.user_id == user.id)
    )
    earned_ids = set(earned_result.scalars().all())

    for badge in all_badges:
        if badge.id in earned_ids:
            continue
        if await _evaluate_condition(badge.condition, user, session, db):
            user_badge = UserBadge(user_id=user.id, badge_id=badge.id)
            db.add(user_badge)
            user.add_xp(badge.xp_reward)
            unlocked.append({
                "slug": badge.slug,
                "name": badge.name,
                "icon": badge.icon,
                "xp_reward": badge.xp_reward,
            })
            logger.info(f"🏆 Badge '{badge.name}' awarded to {user.username}")

    return unlocked


async def _evaluate_condition(condition: dict, user: User, session: StudySession, db: AsyncSession) -> bool:
    """Evaluate a single badge condition."""
    ctype = condition.get("type")

    if ctype == "project_count":
        result = await db.execute(
            select(func.count(Project.id)).where(
                Project.user_id == user.id,
                Project.status == "complete"
            )
        )
        count = result.scalar() or 0
        return count >= condition["threshold"]

    elif ctype == "stretch_projects":
        result = await db.execute(
            select(func.count(Project.id)).where(
                Project.user_id == user.id,
                Project.status == "complete",
                Project.difficulty == "stretch",
            )
        )
        return (result.scalar() or 0) >= condition["threshold"]

    elif ctype == "streak":
        return user.streak_days >= condition["threshold"]

    elif ctype == "focus_score":
        return (
            session.focus_score is not None
            and session.focus_score >= condition["min_score"]
            and session.duration_min >= condition["min_duration_min"]
        )

    elif ctype == "reflections":
        result = await db.execute(
            select(func.count(StudySession.id)).where(
                StudySession.user_id == user.id,
                StudySession.reflection_text.isnot(None),
            )
        )
        return (result.scalar() or 0) >= condition["threshold"]

    elif ctype == "all_core_badges":
        result = await db.execute(
            select(func.count(UserBadge.id))
            .join(Badge, Badge.id == UserBadge.badge_id)
            .where(
                UserBadge.user_id == user.id,
                Badge.slug.in_(CORE_BADGE_SLUGS),
            )
        )
        return (result.scalar() or 0) >= len(CORE_BADGE_SLUGS)

    return False
