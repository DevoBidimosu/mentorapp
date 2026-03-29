"""User model — profile, preferences, gamification state."""

from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from backend.database.db import Base


class User(Base):
    __tablename__ = "users"

    id            = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username      = Column(String(64), unique=True, nullable=False, index=True)
    email         = Column(String(128), unique=True, nullable=False)
    created_at    = Column(DateTime, default=datetime.utcnow)
    last_active   = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Gamification state
    total_xp         = Column(Integer, default=0)
    level            = Column(Integer, default=1)
    streak_days      = Column(Integer, default=0)
    last_session_date = Column(DateTime, nullable=True)

    # Preferences
    learning_style   = Column(String(32), default="project-first")  # project-first | concept-first | challenge-first
    current_focus    = Column(String(256), nullable=True)
    session_count    = Column(Integer, default=0)

    # Character state
    character_stage  = Column(Integer, default=1)   # 1-5: evolves with XP
    character_mood   = Column(String(32), default="neutral")  # neutral | focused | threatening | proud | disappointed

    # Focus monitoring
    total_focus_minutes    = Column(Float, default=0.0)
    total_distraction_count = Column(Integer, default=0)
    avg_focus_interval_min  = Column(Float, default=15.0)

    # Open source / plugin config
    installed_plugins = Column(JSON, default=list)
    custom_settings   = Column(JSON, default=dict)

    # Relationships
    skill_nodes  = relationship("SkillNode", back_populates="user", cascade="all, delete-orphan")
    sessions     = relationship("StudySession", back_populates="user", cascade="all, delete-orphan")
    projects     = relationship("Project", back_populates="user", cascade="all, delete-orphan")
    badges       = relationship("UserBadge", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.username} lv{self.level}>"

    @property
    def xp_to_next_level(self) -> int:
        """XP needed to reach next level (100 * level^1.5)."""
        return int(100 * (self.level ** 1.5))

    def add_xp(self, amount: int) -> dict:
        """Add XP and handle level-up logic. Returns result dict."""
        old_level = self.level
        self.total_xp += amount
        while self.total_xp >= self.xp_to_next_level:
            self.total_xp -= self.xp_to_next_level
            self.level += 1
            # Update character stage every 5 levels
            self.character_stage = min(5, (self.level // 5) + 1)
        leveled_up = self.level > old_level
        return {"xp_added": amount, "leveled_up": leveled_up, "new_level": self.level}
