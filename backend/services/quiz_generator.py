"""
Quiz Generator Service
=======================
Generates quizzes from study material using Groq AI (free).
Supports: multiple choice, short answer, flashcard formats.
Implements spaced repetition scheduling (SM-2 inspired).
Provider: Groq (primary) → OpenRouter → Local → Mock (see ai_router.py)
"""

import json
import logging
from datetime import datetime, timedelta

from backend.services.ai_router import ai_chat
from backend.config import settings

logger = logging.getLogger(__name__)

QUIZ_SYSTEM = """You are the MentorApp Quiz Generator.
Generate quiz questions from the provided study material.
Respond ONLY with a JSON array. Each question object must have:
- question: string
- answer: string (the correct answer)
- distractors: array of 3 wrong answers (for multiple choice)
- q_type: "multiple_choice" | "short_answer" | "flashcard"
- difficulty: float between 0.0 and 1.0
- source_text: the exact excerpt this question tests (under 100 words)

Rules:
- Questions must test UNDERSTANDING, not memorization of exact wording
- Distractors must be plausible (not obviously wrong)
- Mix q_types — at least one of each type
- Short answer questions should be answerable in 1-2 sentences
No text outside the JSON array."""


async def generate_from_text(
    source_text: str,
    skill_name: str,
    user_level: int,
    count: int = 5,
) -> list[dict]:
    """
    Generate quiz questions from a block of study material.

    Args:
        source_text: The notes/content to quiz on
        skill_name: The skill being practiced
        user_level: User's level (1-10) — calibrates difficulty
        count: Number of questions to generate

    Returns:
        List of question dicts
    """
    difficulty_target = min(1.0, user_level / 10.0 + 0.1)

    prompt = f"""Skill being tested: {skill_name}
User level: {user_level}/10 (target difficulty: {difficulty_target:.1f})
Generate exactly {count} questions.

Study material:
---
{source_text[:3000]}
---"""

    raw = await ai_chat(
        system_prompt=QUIZ_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=2000,
        json_mode=True,
    )

    try:
        clean = raw.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
        questions = json.loads(clean)
        if isinstance(questions, dict) and "questions" in questions:
            questions = questions["questions"]
        return questions[:count]
    except Exception as e:
        logger.error(f"Quiz generation parse failed: {e}")
        return _mock_questions(skill_name, count)


def calculate_next_review(
    attempts: list[dict],
    was_correct: bool,
    time_taken_s: float,
) -> datetime:
    """
    Spaced repetition scheduler (SM-2 inspired).
    Returns the next recommended review datetime.
    """
    if not was_correct:
        return datetime.utcnow() + timedelta(minutes=10)

    n = len(attempts) if attempts else 0
    if n == 0:
        interval_hours = 24
    elif n == 1:
        interval_hours = 72
    else:
        interval_hours = min(720, 168 * (n - 1))

    if was_correct and time_taken_s < 10:
        interval_hours = int(interval_hours * 1.2)

    return datetime.utcnow() + timedelta(hours=interval_hours)


def score_session_quiz(attempts: list[dict]) -> dict:
    """
    Calculate quiz performance for a session.
    Returns: {score, correct, total, weak_areas}
    """
    if not attempts:
        return {"score": 0.0, "correct": 0, "total": 0, "weak_areas": []}

    correct = sum(1 for a in attempts if a.get("is_correct", False))
    total = len(attempts)
    score = correct / total if total > 0 else 0.0
    weak = [a["question"][:60] for a in attempts if not a.get("is_correct", False)]
    return {"score": score, "correct": correct, "total": total, "weak_areas": weak}


def _mock_questions(skill: str, count: int) -> list[dict]:
    templates = [
        {
            "question": f"What is the primary purpose of {skill}?",
            "answer": f"{skill} is used to solve a specific category of problems efficiently.",
            "distractors": ["To make code longer", "To avoid testing", "To slow down development"],
            "q_type": "multiple_choice",
            "difficulty": 0.3,
            "source_text": f"Introduction to {skill}",
        },
        {
            "question": f"In your own words, explain how {skill} works.",
            "answer": f"{skill} operates by applying a core mechanism to transform inputs into outputs.",
            "distractors": [],
            "q_type": "short_answer",
            "difficulty": 0.5,
            "source_text": f"How {skill} works",
        },
        {
            "question": f"What is a common pitfall when using {skill}?",
            "answer": "Not handling edge cases and assuming the happy path always applies.",
            "distractors": ["Using it too much", "Writing tests", "Reading documentation"],
            "q_type": "multiple_choice",
            "difficulty": 0.7,
            "source_text": f"Common {skill} mistakes",
        },
    ]
    return templates[:min(count, len(templates))]
