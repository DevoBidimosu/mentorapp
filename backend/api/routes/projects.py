"""Projects API routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional
import uuid

from backend.database.db import get_db
from backend.models.user import User
from backend.models.session import Project
from backend.models.skill_graph import SkillNode
from backend.services.project_generator import generate_projects
from backend.services.skill_service import get_user_skills

router = APIRouter()


class GenerateProjectsRequest(BaseModel):
    user_id: str


class CreateProjectRequest(BaseModel):
    user_id: str
    title: str
    pitch: str
    skills: list[str] = []
    constraints: Optional[str] = None
    deliverable: Optional[str] = None
    mentor_mode: str = "co-builder"
    difficulty: str = "match"


class CompleteProjectRequest(BaseModel):
    project_id: str
    repo_url: Optional[str] = None
    demo_url: Optional[str] = None


@router.post("/generate")
async def generate(req: GenerateProjectsRequest, db: AsyncSession = Depends(get_db)):
    user = await db.get(User, req.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    skills = await get_user_skills(req.user_id, db)
    skill_nodes_dicts = [
        {
            "name": s.name,
            "domain": s.domain,
            "level": s.level,
            "confidence": s.confidence,
            "gaps": s.gaps or [],
        }
        for s in skills
    ]
    briefs = await generate_projects(
        username=user.username,
        level=user.level,
        learning_style=user.learning_style,
        current_focus=user.current_focus or "",
        session_count=user.session_count,
        total_xp=user.total_xp,
        skill_nodes=skill_nodes_dicts,
    )
    return {"projects": briefs}


@router.post("/")
async def create_project(req: CreateProjectRequest, db: AsyncSession = Depends(get_db)):
    project = Project(
        id=str(uuid.uuid4()),
        user_id=req.user_id,
        title=req.title,
        pitch=req.pitch,
        skills=req.skills,
        constraints=req.constraints,
        deliverable=req.deliverable,
        mentor_mode=req.mentor_mode,
        difficulty=req.difficulty,
        status="active",
    )
    db.add(project)
    await db.commit()
    return {"project_id": project.id, "status": "active"}


@router.post("/{project_id}/complete")
async def complete_project(project_id: str, req: CompleteProjectRequest, db: AsyncSession = Depends(get_db)):
    from datetime import datetime
    project = await db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    project.status = "complete"
    project.completed_at = datetime.utcnow()
    if req.repo_url:
        project.repo_url = req.repo_url
    if req.demo_url:
        project.demo_url = req.demo_url
    await db.commit()
    return {"status": "complete", "project_id": project_id}


@router.get("/{user_id}/history")
async def project_history(user_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Project)
        .where(Project.user_id == user_id)
        .order_by(Project.created_at.desc())
    )
    projects = result.scalars().all()
    return [
        {
            "id": p.id, "title": p.title, "pitch": p.pitch,
            "difficulty": p.difficulty, "status": p.status,
            "created_at": p.created_at, "completed_at": p.completed_at,
            "skills": p.skills, "repo_url": p.repo_url,
        }
        for p in projects
    ]
