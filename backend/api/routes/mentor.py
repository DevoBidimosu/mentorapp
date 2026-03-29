"""Mentor Engine API routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional

from backend.database.db import get_db
from backend.models.user import User
from backend.models.session import Project, StudySession
from backend.services.mentor_engine import chat
from backend.services.skill_service import get_weakest_skills

router = APIRouter()


class ChatRequest(BaseModel):
    user_id: str
    session_id: Optional[str] = None
    project_id: Optional[str] = None
    mode: str = "co-builder"
    conversation_history: list[dict] = []
    message: str


@router.post("/chat")
async def mentor_chat(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    user = await db.get(User, req.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    project = None
    if req.project_id:
        project = await db.get(Project, req.project_id)

    weak_skills = await get_weakest_skills(req.user_id, db, limit=3)
    gaps = [gap for s in weak_skills for gap in (s.gaps or [])]

    response = await chat(
        username=user.username,
        level=user.level,
        session_count=user.session_count,
        project_title=project.title if project else None,
        project_constraints=project.constraints if project else None,
        project_skills=project.skills if project else [],
        mode=req.mode,
        conversation_history=req.conversation_history,
        user_message=req.message,
        skill_gaps=gaps,
    )

    # Track mentor stats on the session
    if req.session_id:
        session = await db.get(StudySession, req.session_id)
        if session:
            session.mentor_mode_used = req.mode
            session.chat_messages = (session.chat_messages or 0) + 1
            await db.commit()

    return {
        "response": response,
        "mode": req.mode,
    }


@router.get("/modes")
async def get_mentor_modes():
    return {
        "modes": [
            {
                "id": "explainer",
                "name": "Explainer",
                "description": "Breaks down concepts step by step before you code.",
                "icon": "📖",
                "best_for": "New concepts, feeling stuck",
            },
            {
                "id": "challenger",
                "name": "Challenger",
                "description": "Guides you with Socratic questions — never gives direct answers.",
                "icon": "🔍",
                "best_for": "Deep understanding, avoiding shortcuts",
            },
            {
                "id": "co-builder",
                "name": "Co-builder",
                "description": "Pair programs with you — you drive, mentor navigates.",
                "icon": "🤝",
                "best_for": "Active building, code reviews",
            },
        ]
    }
