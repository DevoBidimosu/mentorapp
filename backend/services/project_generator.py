"""
Project Generator Service
==========================
Generates contextually appropriate project briefs using Groq AI (free).
Difficulty calibrated to user's skill graph: consolidate / match / stretch.
Provider: Groq (primary) → OpenRouter → Local → Mock (see ai_router.py)
"""

import json
import logging

from backend.services.ai_router import ai_chat
from backend.config import settings

logger = logging.getLogger(__name__)

DIFFICULTY_RATIOS = {
    "consolidate": (0.80, 0.20),   # 80% known, 20% new
    "match":       (0.60, 0.40),
    "stretch":     (0.30, 0.70),
}

SYSTEM_PROMPT = """You are the MentorApp Project Generator.
Your job is to create REAL, BUILDABLE project briefs that:
1. Target specific skill gaps in the user's knowledge graph
2. Include a "twist" constraint that prevents copy-paste solutions
3. Are completable in one focused session (60-180 minutes)
4. Have a clear, verifiable deliverable

Respond ONLY with a JSON array of exactly 3 project briefs.
Each brief must have these exact keys:
- title: string (memorable project name)
- pitch: string (one compelling sentence)
- skills: array of strings (skill names this targets)
- constraints: string (the twist — e.g. "no CSS framework allowed")
- deliverable: string (what "done" looks like exactly)
- mentor_mode: string (one of: explainer, challenger, co-builder)
- difficulty: string (consolidate, match, or stretch)
- estimated_minutes: integer (60-180)

Do not include any text outside the JSON array."""


async def generate_projects(
    username: str,
    level: int,
    learning_style: str,
    current_focus: str,
    session_count: int,
    total_xp: int,
    skill_nodes: list[dict],
) -> list[dict]:
    """
    Generate 3 project options (consolidate / match / stretch) for the user.
    Returns list of project brief dicts.
    """
    skill_summary = _build_skill_summary(skill_nodes)
    user_context = (
        f"  Username: {username}\n"
        f"  Level: {level}\n"
        f"  Learning style: {learning_style}\n"
        f"  Current focus: {current_focus or 'unspecified'}\n"
        f"  Sessions completed: {session_count}\n"
        f"  Total XP: {total_xp}"
    )

    user_message = f"""User Profile:
{user_context}

Current Skill Graph:
{skill_summary}

Generate 3 project briefs:
- Brief 1: CONSOLIDATE difficulty (reinforce existing skills, minor new element)
- Brief 2: MATCH difficulty (balanced challenge, significant new territory)
- Brief 3: STRETCH difficulty (ambitious, 70% new ground, most growth potential)

Tailor each project to be in the domain of "{current_focus or learning_style}".
Focus on their WEAKEST skill nodes and known GAPS."""

    raw = await ai_chat(
        system_prompt=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
        max_tokens=settings.MAX_TOKENS,
        json_mode=True,
    )

    try:
        # Strip markdown fences if present
        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
        projects = json.loads(clean)
        if isinstance(projects, dict) and "projects" in projects:
            projects = projects["projects"]
        if not projects:
            logger.warning("AI returned empty project list — using mock")
            return _mock_projects(current_focus or "web dev")
        logger.info(f"Generated {len(projects)} projects for {username}")
        return projects[:3]
    except Exception as e:
        logger.error(f"Project generation parse failed: {e} — using mock")
        return _mock_projects(current_focus or "web dev")


def _build_skill_summary(nodes: list[dict]) -> str:
    if not nodes:
        return "No skills registered yet — generate beginner-friendly projects."
    lines = []
    for n in sorted(nodes, key=lambda x: x.get("level", 5)):
        gaps_str = ", ".join(n.get("gaps", [])[:3]) or "none identified"
        lines.append(
            f"  - {n['name']} [{n.get('domain','general')}] "
            f"Level {n.get('level',1)}/10 | "
            f"Confidence: {n.get('confidence',0.5):.0%} | Gaps: {gaps_str}"
        )
    return "\n".join(lines)


def _mock_projects(focus: str) -> list[dict]:
    """Fallback mock projects when all AI providers are unavailable."""
    return [
        {
            "title": "Vanilla JS Todo (No Framework)",
            "pitch": "Build a fully functional todo app using only vanilla JS, HTML, and CSS.",
            "skills": ["JavaScript", "DOM manipulation", "CSS"],
            "constraints": "Zero external libraries. Must persist to localStorage.",
            "deliverable": "Working todo app with add/edit/delete/complete, persisted across refreshes.",
            "mentor_mode": "co-builder",
            "difficulty": "consolidate",
            "estimated_minutes": 60,
        },
        {
            "title": "REST API with Auth",
            "pitch": "Build a secured REST API with JWT authentication from scratch.",
            "skills": ["Python", "FastAPI", "JWT", "Authentication"],
            "constraints": "No auth library — implement JWT signing manually. Must include tests.",
            "deliverable": "API with /register, /login, and one protected endpoint. All tests pass.",
            "mentor_mode": "challenger",
            "difficulty": "match",
            "estimated_minutes": 120,
        },
        {
            "title": "Real-time Collaborative Editor",
            "pitch": "Build a minimal collaborative text editor using WebSockets.",
            "skills": ["WebSockets", "React", "Conflict resolution", "State sync"],
            "constraints": "Operational transform (not CRDT). No third-party collab libraries.",
            "deliverable": "Two browser tabs can edit the same document with live sync. No conflicts.",
            "mentor_mode": "explainer",
            "difficulty": "stretch",
            "estimated_minutes": 180,
        },
    ]
