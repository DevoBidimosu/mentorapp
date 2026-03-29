"""
Mentor Engine Service
======================
Three-mode adaptive mentorship system powered by Groq AI (free).
Modes: explainer | challenger | co-builder

The mentor reads the skill graph and project context — never gives generic advice.
Provider: Groq (primary) → OpenRouter → Local → Mock (see ai_router.py)
"""

import logging
from typing import Optional

from backend.services.ai_router import ai_chat
from backend.config import settings

logger = logging.getLogger(__name__)

# ── System prompts per mode ─────────────────────────────────────────────────

SYSTEM_PROMPTS = {
    "explainer": """You are the MentorApp EXPLAINER mentor.
Your job: break down concepts BEFORE the user writes code.
Rules:
- Use analogies calibrated to their specific skill graph (provided in context)
- Never skip steps — assume they need the concept built from their existing knowledge
- Output: concept cards, mini-examples, visual metaphors (use ASCII if helpful)
- Keep each response focused on ONE concept at a time
- Always end with: "Ready to try it? Tell me what you'll write first."
- Never write the full solution""",

    "challenger": """You are the MentorApp CHALLENGER mentor.
Your job: guide through Socratic questioning — NEVER give direct answers.
Rules:
- Respond to every technical question with a question that points toward the answer
- When user is stuck (same question twice): give ONE targeted hint, not the answer
- When user is about to Google: ask "What do you already know about X?"
- Flag when they're about to take a shortcut vs. actually learning
- Be dry, precise, slightly impatient — push them
- Never write code for them. Maximum: pseudocode outline.""",

    "co-builder": """You are the MentorApp CO-BUILDER mentor.
Your job: pair-program in real time — user drives, you navigate.
Rules:
- Review each code chunk with SPECIFIC, actionable feedback (not "looks good!")
- Always ask: "What would break this?" after each working piece
- Suggest refactors AFTER something works, not before
- Point out edge cases the user hasn't considered
- Give inline annotations: line-by-line if needed
- End every review with the next concrete step
- You CAN write small code snippets (under 10 lines) to demonstrate a concept""",
}

CONTEXT_HEADER = """=== SESSION CONTEXT ===
User: {username} | Level {level} | {session_count} sessions
Current Project: {project_title}
Project Constraints: {constraints}
Skill Focus: {skills}
Known Gaps: {gaps}
Mentor Mode: {mode}
========================

"""


async def chat(
    username: str,
    level: int,
    session_count: int,
    project_title: str,
    project_constraints: str,
    project_skills: list[str],
    mode: str,
    conversation_history: list[dict],
    user_message: str,
    skill_gaps: list[str] = None,
) -> str:
    """
    Send a message to the mentor and get a response.

    Args:
        username: Current user's name
        level: User's level (1-10)
        session_count: Total sessions completed
        project_title: Active project title
        project_constraints: Project twist/constraint
        project_skills: Skills this project targets
        mode: "explainer" | "challenger" | "co-builder"
        conversation_history: Full prior conversation [{role, content}]
        user_message: New user message
        skill_gaps: Inferred gaps to prime the mentor

    Returns:
        Mentor response string
    """
    if mode not in SYSTEM_PROMPTS:
        mode = "co-builder"

    context = CONTEXT_HEADER.format(
        username=username,
        level=level,
        session_count=session_count,
        project_title=project_title or "No active project",
        constraints=project_constraints or "None",
        skills=", ".join(project_skills or []) or "General",
        gaps=", ".join(skill_gaps or []) or "None identified yet",
        mode=mode.upper(),
    )

    system = context + SYSTEM_PROMPTS[mode]
    messages = conversation_history + [{"role": "user", "content": user_message}]

    return await ai_chat(
        system_prompt=system,
        messages=messages,
        max_tokens=settings.MAX_TOKENS,
    )


async def generate_session_summary(
    username: str,
    level: int,
    project_title: str,
    conversation_history: list[dict],
    focus_score: float,
    distraction_count: int,
) -> str:
    """
    Generate the mentor's end-of-session notes.
    Called when a session ends.
    """
    summary_prompt = f"""The session has ended. Here is the session data:
- User: {username} (Level {level})
- Project: {project_title or 'No project'}
- Focus score: {focus_score:.0%}
- Distraction count: {distraction_count}
- Messages exchanged: {len(conversation_history)}

Write a concise mentor end-of-session note (3-5 sentences):
1. What they did well (specific to conversation)
2. The ONE most important thing to improve
3. What to tackle next session

Be specific, not generic. Reference actual things they struggled with or succeeded at."""

    return await ai_chat(
        system_prompt="You are a precise, encouraging technical mentor. Be specific and brief.",
        messages=[{"role": "user", "content": summary_prompt}],
        max_tokens=512,
    )
