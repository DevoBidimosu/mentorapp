"""Models package — import all so SQLAlchemy registers them."""

from backend.models.user import User
from backend.models.skill_graph import SkillNode, SkillExercise
from backend.models.session import (
    StudySession, Project, QuizQuestion,
    QuizAttempt, CharacterState, Badge, UserBadge
)

__all__ = [
    "User", "SkillNode", "SkillExercise",
    "StudySession", "Project", "QuizQuestion",
    "QuizAttempt", "CharacterState", "Badge", "UserBadge",
]
