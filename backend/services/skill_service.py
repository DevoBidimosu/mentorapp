"""
Skill Service
=============
CRUD and analysis operations on the user's skill graph.
Infers skill gaps from session performance and mentor annotations.
"""

import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional

from backend.models.user import User
from backend.models.skill_graph import SkillNode, SkillExercise

logger = logging.getLogger(__name__)


async def get_user_skills(user_id: str, db: AsyncSession) -> list[SkillNode]:
    result = await db.execute(
        select(SkillNode).where(SkillNode.user_id == user_id)
    )
    return result.scalars().all()


async def get_weakest_skills(user_id: str, db: AsyncSession, limit: int = 5) -> list[SkillNode]:
    """Return the user's weakest skill nodes, ordered by level then confidence."""
    result = await db.execute(
        select(SkillNode)
        .where(SkillNode.user_id == user_id)
        .order_by(SkillNode.level.asc(), SkillNode.confidence.asc())
        .limit(limit)
    )
    return result.scalars().all()


async def upsert_skill(
    user_id: str,
    name: str,
    domain: str,
    level: int = 1,
    db: AsyncSession = None,
) -> SkillNode:
    """Create or retrieve a skill node."""
    result = await db.execute(
        select(SkillNode).where(
            SkillNode.user_id == user_id,
            SkillNode.name == name,
        )
    )
    node = result.scalar_one_or_none()
    if node is None:
        node = SkillNode(user_id=user_id, name=name, domain=domain, level=level)
        db.add(node)
        await db.flush()
    return node


async def record_exercise(
    skill_node_id: str,
    project_id: Optional[str],
    session_id: Optional[str],
    is_new: bool,
    performance: float,
    mentor_notes: Optional[str],
    db: AsyncSession,
) -> SkillExercise:
    exercise = SkillExercise(
        skill_node_id=skill_node_id,
        project_id=project_id,
        session_id=session_id,
        is_new=int(is_new),
        performance=performance,
        mentor_notes=mentor_notes,
    )
    db.add(exercise)
    await db.flush()

    # Update the skill node itself
    node = await db.get(SkillNode, skill_node_id)
    if node:
        node.update_from_session(
            performance_score=performance,
            new_gaps=[]  # gaps are added separately via mentor annotation
        )
    return exercise


async def annotate_gaps(
    skill_node_id: str,
    new_gaps: list[str],
    db: AsyncSession,
):
    """Add inferred gaps to a skill node (from mentor analysis)."""
    node = await db.get(SkillNode, skill_node_id)
    if node:
        existing = set(node.gaps or [])
        existing.update(new_gaps)
        node.gaps = list(existing)


async def build_skill_graph_summary(user_id: str, db: AsyncSession) -> dict:
    """
    Build a structured summary of the user's skill graph for:
    - Project generator context
    - Mentor engine context
    - Frontend visualization
    """
    nodes = await get_user_skills(user_id, db)
    if not nodes:
        return {"total_skills": 0, "domains": {}, "weakest": [], "strongest": [], "all_gaps": []}

    # Group by domain
    domains: dict[str, list] = {}
    for n in nodes:
        domains.setdefault(n.domain, []).append({
            "name": n.name,
            "level": n.level,
            "confidence": round(n.confidence, 2),
            "gaps": n.gaps or [],
        })

    sorted_nodes = sorted(nodes, key=lambda x: (x.level, x.confidence))
    weakest = [{"name": n.name, "level": n.level, "gaps": n.gaps} for n in sorted_nodes[:3]]
    strongest = [{"name": n.name, "level": n.level} for n in reversed(sorted_nodes[-3:])]
    all_gaps = list({gap for n in nodes for gap in (n.gaps or [])})

    return {
        "total_skills": len(nodes),
        "domains": domains,
        "weakest": weakest,
        "strongest": strongest,
        "all_gaps": all_gaps,
    }


async def seed_onboarding_skills(
    user_id: str,
    domain: str,
    self_reported_level: int,
    db: AsyncSession,
):
    """
    Seed initial skill nodes from onboarding answers.
    Creates starter nodes with level biased toward self-reported level.
    """
    starter_skills = {
        "web dev": ["HTML/CSS", "JavaScript", "React", "Node.js", "REST APIs"],
        "ML":      ["Python", "NumPy", "Pandas", "scikit-learn", "PyTorch"],
        "design":  ["Figma", "Typography", "Color theory", "Layout", "User research"],
        "data":    ["SQL", "Python", "Data visualization", "Statistics", "ETL"],
        "mobile":  ["React Native", "Swift", "Kotlin", "APIs", "State management"],
    }
    skills = starter_skills.get(domain, ["General programming", "Problem solving", "Documentation"])
    base_level = max(1, min(8, self_reported_level))

    for i, skill_name in enumerate(skills):
        # Spread levels around the reported level
        level = max(1, base_level + [-2, -1, 0, 0, 1][i % 5])
        await upsert_skill(user_id=user_id, name=skill_name, domain=domain, level=level, db=db)

    await db.commit()
    logger.info(f"✅ Seeded {len(skills)} skills for user {user_id} in domain '{domain}'")
