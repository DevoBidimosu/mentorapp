"""Session API routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
import uuid

from backend.database.db import get_db
from backend.models.user import User
from backend.models.session import StudySession, Project
from backend.services.behavior_tracker import analyze_session, DistractionEvent, get_avatar_reaction
from backend.services.gamification_service import award_session_xp
from backend.services.mentor_engine import generate_session_summary

router = APIRouter()


class StartSessionRequest(BaseModel):
    user_id: str
    project_id: Optional[str] = None


class EndSessionRequest(BaseModel):
    session_id: str
    distraction_events: list[dict]
    reflection_text: Optional[str] = None


class DistractionEventRequest(BaseModel):
    session_id: str
    event_type: str   # mouse_exit | tab_switch | inactivity
    duration_sec: float
    consecutive_count: int


@router.post("/start")
async def start_session(req: StartSessionRequest, db: AsyncSession = Depends(get_db)):
    session = StudySession(
        id=str(uuid.uuid4()),
        user_id=req.user_id,
        project_id=req.project_id,
    )
    db.add(session)
    await db.commit()
    return {"session_id": session.id, "started_at": session.started_at}


@router.post("/end")
async def end_session(req: EndSessionRequest, db: AsyncSession = Depends(get_db)):
    session = await db.get(StudySession, req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    events = [
        DistractionEvent(
            at_minute=e.get("at_minute", 0),
            event_type=e.get("event_type", "unknown"),
            duration_sec=e.get("duration_sec", 0),
            recovered_sec=e.get("recovered_sec", 0),
        )
        for e in req.distraction_events
    ]

    analysis = analyze_session(events, session.duration_min or 1)
    session.end_session(
        focus_score=analysis["focus_score"],
        distraction_count=analysis["distraction_count"],
    )
    session.distraction_pattern = req.distraction_events
    if req.reflection_text:
        session.reflection_text = req.reflection_text

    user = await db.get(User, session.user_id)
    if user:
        user.session_count += 1
        user.total_focus_minutes += session.duration_min or 0

        gamification_result = await award_session_xp(user, session, db)
        project_obj = await db.get(Project, session.project_id) if session.project_id else None
        mentor_notes = await generate_session_summary(
            username=user.username,
            level=user.level,
            project_title=project_obj.title if project_obj else None,
            conversation_history=[],
            focus_score=analysis["focus_score"],
            distraction_count=analysis["distraction_count"],
        )
        session.mentor_end_notes = mentor_notes
        await db.commit()

        return {
            "session": {
                "id": session.id,
                "duration_min": session.duration_min,
                "focus_score": session.focus_score,
            },
            "analysis": analysis,
            "gamification": gamification_result,
            "mentor_notes": mentor_notes,
        }

    return {"session": {"id": session.id}, "analysis": analysis}


@router.post("/distraction")
async def report_distraction(req: DistractionEventRequest, db: AsyncSession = Depends(get_db)):
    """Called by frontend when a distraction event is detected in real-time."""
    reaction = get_avatar_reaction(
        consecutive_distractions=req.consecutive_count,
        distraction_type=req.event_type,
    )
    return {"avatar_reaction": reaction}


@router.get("/{user_id}")
async def get_user_sessions(user_id: str, limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(StudySession)
        .where(StudySession.user_id == user_id)
        .order_by(StudySession.started_at.desc())
        .limit(limit)
    )
    sessions = result.scalars().all()
    return [
        {
            "id": s.id,
            "started_at": s.started_at,
            "duration_min": s.duration_min,
            "focus_score": s.focus_score,
            "xp_earned": s.xp_earned,
            "badges_unlocked": s.badges_unlocked,
            "project_id": s.project_id,
        }
        for s in sessions
    ]
