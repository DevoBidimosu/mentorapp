"""Study session model — logs every work/study period."""

from sqlalchemy import Column, String, Integer, Float, ForeignKey, DateTime, JSON, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from backend.database.db import Base


class StudySession(Base):
    __tablename__ = "study_sessions"

    id             = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id        = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    project_id     = Column(String, ForeignKey("projects.id"), nullable=True)
    started_at     = Column(DateTime, default=datetime.utcnow)
    ended_at       = Column(DateTime, nullable=True)
    duration_min   = Column(Float, default=0.0)

    # Focus metrics
    focus_score          = Column(Float, default=0.0)   # 0.0-1.0
    distraction_count    = Column(Integer, default=0)
    distraction_pattern  = Column(JSON, default=list)   # [{at_minute: 5, type: "mouse_exit"}, ...]
    avg_focus_interval   = Column(Float, default=0.0)   # minutes between distractions

    # Mentor usage
    mentor_mode_used     = Column(String(32), nullable=True)  # explainer/challenger/co-builder
    mentor_switches      = Column(Integer, default=0)
    chat_messages        = Column(Integer, default=0)

    # Gamification
    xp_earned            = Column(Integer, default=0)
    badges_unlocked      = Column(JSON, default=list)

    # Content
    reflection_text      = Column(Text, nullable=True)
    mentor_end_notes     = Column(Text, nullable=True)  # AI mentor's session summary

    # Relationships
    user                 = relationship("User", back_populates="sessions")
    project              = relationship("Project", back_populates="sessions")
    quiz_attempts        = relationship("QuizAttempt", back_populates="session",
                                        cascade="all, delete-orphan")

    @property
    def is_active(self) -> bool:
        return self.ended_at is None

    def end_session(self, focus_score: float, distraction_count: int):
        self.ended_at = datetime.utcnow()
        elapsed = (self.ended_at - self.started_at).total_seconds() / 60
        self.duration_min = round(elapsed, 2)
        self.focus_score = focus_score
        self.distraction_count = distraction_count


class Project(Base):
    __tablename__ = "projects"

    id           = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id      = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    title        = Column(String(256), nullable=False)
    pitch        = Column(Text, nullable=False)
    skills       = Column(JSON, default=list)      # list of skill_node names targeted
    constraints  = Column(Text, nullable=True)     # the "twist" constraint
    deliverable  = Column(Text, nullable=True)
    mentor_mode  = Column(String(32), default="co-builder")
    difficulty   = Column(String(32), default="match")  # consolidate/match/stretch
    status       = Column(String(32), default="pending")  # pending/active/complete/abandoned

    # Enrichment
    repo_url     = Column(String(512), nullable=True)
    demo_url     = Column(String(512), nullable=True)
    screenshot   = Column(String(512), nullable=True)

    created_at   = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    user         = relationship("User", back_populates="projects")
    sessions     = relationship("StudySession", back_populates="project")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id           = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id      = Column(String, ForeignKey("users.id"), nullable=False)
    skill_node_id = Column(String, ForeignKey("skill_nodes.id"), nullable=True)
    session_id   = Column(String, ForeignKey("study_sessions.id"), nullable=True)

    question     = Column(Text, nullable=False)
    answer       = Column(Text, nullable=False)
    distractors  = Column(JSON, default=list)   # wrong answers for multiple choice
    q_type       = Column(String(32), default="multiple_choice")  # mc/short_answer/flashcard
    difficulty   = Column(Float, default=0.5)
    source_text  = Column(Text, nullable=True)  # excerpt that generated this question

    created_at   = Column(DateTime, default=datetime.utcnow)
    attempts     = relationship("QuizAttempt", back_populates="question",
                                cascade="all, delete-orphan")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id           = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    question_id  = Column(String, ForeignKey("quiz_questions.id"), nullable=False)
    session_id   = Column(String, ForeignKey("study_sessions.id"), nullable=True)
    user_answer  = Column(Text, nullable=False)
    is_correct   = Column(Boolean, default=False)
    time_taken_s = Column(Float, default=0.0)
    attempted_at = Column(DateTime, default=datetime.utcnow)

    question     = relationship("QuizQuestion", back_populates="attempts")
    session      = relationship("StudySession", back_populates="quiz_attempts")


class CharacterState(Base):
    """Persistent avatar character state — evolves with user's productivity."""
    __tablename__ = "character_states"

    id              = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id         = Column(String, ForeignKey("users.id"), nullable=False, unique=True)
    stage           = Column(Integer, default=1)   # 1-5: visual evolution tier
    current_mood    = Column(String(32), default="neutral")
    distraction_streak = Column(Integer, default=0)  # consecutive distractions
    unlocked_animations = Column(JSON, default=list)  # ["blade_sharpen", "stare_intense", ...]
    personality_flags   = Column(JSON, default=dict)  # {"sarcastic": True, "proud": False}
    total_stares        = Column(Integer, default=0)
    total_threats       = Column(Integer, default=0)
    created_at          = Column(DateTime, default=datetime.utcnow)
    updated_at          = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Badge(Base):
    __tablename__ = "badges"

    id          = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    slug        = Column(String(64), unique=True, nullable=False)
    name        = Column(String(128), nullable=False)
    description = Column(Text, nullable=False)
    icon        = Column(String(256), nullable=True)
    condition   = Column(JSON, nullable=False)   # {"type": "project_count", "threshold": 1}
    xp_reward   = Column(Integer, default=50)


class UserBadge(Base):
    __tablename__ = "user_badges"

    id          = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id     = Column(String, ForeignKey("users.id"), nullable=False)
    badge_id    = Column(String, ForeignKey("badges.id"), nullable=False)
    earned_at   = Column(DateTime, default=datetime.utcnow)

    user        = relationship("User", back_populates="badges")
