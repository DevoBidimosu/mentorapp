"""Skills API Routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional

from backend.database.db import get_db
from backend.services.skill_service import (
    get_user_skills, upsert_skill, annotate_gaps,
    seed_onboarding_skills, build_skill_graph_summary
)

router = APIRouter()


class AddSkillRequest(BaseModel):
    user_id: str
    name: str
    domain: str
    level: int = 1


class AddGapsRequest(BaseModel):
    skill_node_id: str
    gaps: list[str]


class OnboardingRequest(BaseModel):
    user_id: str
    domain: str
    self_reported_level: int


@router.get("/{user_id}")
async def get_skill_graph(user_id: str, db: AsyncSession = Depends(get_db)):
    """Return user's full skill graph summary."""
    summary = await build_skill_graph_summary(user_id, db)
    nodes = await get_user_skills(user_id, db)
    return {
        "summary": summary,
        "skills": [
            {
                "id": n.id, "name": n.name, "domain": n.domain,
                "level": n.level, "confidence": round(n.confidence, 2),
                "gaps": n.gaps or [], "pinned": bool(n.pinned),
                "last_practiced": n.last_practiced,
            }
            for n in nodes
        ],
    }


@router.get("/")
async def list_skills(db: AsyncSession = Depends(get_db)):
    return {"skills": [], "message": "Skills endpoint active — use /skills/{user_id}"}


@router.post("/")
async def add_skill(req: AddSkillRequest, db: AsyncSession = Depends(get_db)):
    node = await upsert_skill(
        user_id=req.user_id, name=req.name,
        domain=req.domain, level=req.level, db=db
    )
    await db.commit()
    return {"status": "created", "skill_id": node.id, "name": node.name}


@router.post("/gaps")
async def add_gaps(req: AddGapsRequest, db: AsyncSession = Depends(get_db)):
    """Annotate specific gaps on a skill node."""
    await annotate_gaps(req.skill_node_id, req.gaps, db)
    await db.commit()
    return {"status": "updated", "skill_node_id": req.skill_node_id, "gaps_added": req.gaps}


@router.post("/onboarding")
async def onboarding_seed(req: OnboardingRequest, db: AsyncSession = Depends(get_db)):
    """Seed starter skill nodes from onboarding survey."""
    await seed_onboarding_skills(
        user_id=req.user_id,
        domain=req.domain,
        self_reported_level=req.self_reported_level,
        db=db,
    )
    return {"status": "seeded", "domain": req.domain, "level": req.self_reported_level}
