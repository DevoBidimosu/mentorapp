"""Skill Graph models — living map of user's knowledge and gaps."""

from sqlalchemy import Column, String, Integer, Float, ForeignKey, DateTime, JSON, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from backend.database.db import Base


class SkillNode(Base):
    """A single skill in the user's knowledge graph."""
    __tablename__ = "skill_nodes"

    id             = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id        = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    name           = Column(String(128), nullable=False)
    domain         = Column(String(64), nullable=False)   # "web dev", "ML", "design", etc.
    level          = Column(Integer, default=1)            # 1-10
    confidence     = Column(Float, default=0.5)           # 0.0-1.0 (inferred from outputs)
    gaps           = Column(JSON, default=list)           # specific sub-skills that are weak
    pinned         = Column(Integer, default=0)           # user-pinned for focus
    last_practiced = Column(DateTime, nullable=True)
    created_at     = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user           = relationship("User", back_populates="skill_nodes")
    exercises      = relationship("SkillExercise", back_populates="skill_node",
                                  cascade="all, delete-orphan")

    def __repr__(self):
        return f"<SkillNode {self.name} lv{self.level}>"

    def update_from_session(self, performance_score: float, new_gaps: list):
        """Called after a project session. Updates level and gaps."""
        # Level up if performance is high
        if performance_score >= 0.8 and self.level < 10:
            self.level = min(10, self.level + 1)
        elif performance_score < 0.4 and self.level > 1:
            self.level = max(1, self.level - 1)

        # Update confidence using exponential moving average
        self.confidence = 0.7 * self.confidence + 0.3 * performance_score

        # Merge gaps
        existing = set(self.gaps or [])
        existing.update(new_gaps)
        self.gaps = list(existing)
        self.last_practiced = datetime.utcnow()


class SkillExercise(Base):
    """Records each time a skill was exercised in a project."""
    __tablename__ = "skill_exercises"

    id            = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    skill_node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=False)
    project_id    = Column(String, ForeignKey("projects.id"), nullable=True)
    session_id    = Column(String, ForeignKey("study_sessions.id"), nullable=True)
    is_new        = Column(Integer, default=0)    # 1 = first time using this skill
    performance   = Column(Float, default=0.5)   # 0.0-1.0
    exercised_at  = Column(DateTime, default=datetime.utcnow)
    mentor_notes  = Column(Text, nullable=True)

    skill_node    = relationship("SkillNode", back_populates="exercises")
