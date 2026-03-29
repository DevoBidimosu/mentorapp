"""Quiz API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional

from backend.database.db import get_db
from backend.services.quiz_generator import generate_from_text

router = APIRouter()


class GenerateQuizRequest(BaseModel):
    user_id: str
    source_text: str
    skill_name: str = "general"
    session_id: Optional[str] = None
    level: int = 3
    count: int = 5


class QuizAnswerRequest(BaseModel):
    question_id: str
    user_answer: str
    time_taken_s: float
    session_id: Optional[str] = None


@router.post("/generate")
async def generate_quiz(req: GenerateQuizRequest):
    if not req.source_text.strip():
        raise HTTPException(status_code=422, detail="source_text must not be empty")
    questions = await generate_from_text(
        source_text=req.source_text,
        skill_name=req.skill_name,
        user_level=req.level,
        count=req.count,
    )
    return {"questions": questions, "count": len(questions), "skill": req.skill_name}


@router.post("/answer")
async def submit_quiz_answer(req: QuizAnswerRequest, db: AsyncSession = Depends(get_db)):
    return {"question_id": req.question_id, "recorded": True, "next_review": None}


@router.get("/due/{user_id}")
async def get_due_quizzes(user_id: str, limit: int = 10, db: AsyncSession = Depends(get_db)):
    return {"due": [], "user_id": user_id, "count": 0}


@router.get("/")
async def list_quizzes():
    return {"quizzes": []}
