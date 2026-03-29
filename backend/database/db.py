"""
MentorApp Database Layer
=========================
Async SQLAlchemy with SQLite (swappable to PostgreSQL via DATABASE_URL).
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from backend.config import settings
import logging

logger = logging.getLogger(__name__)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def init_db():
    """Create all tables on startup."""
    # Import all models so SQLAlchemy registers them
    from backend.models import user, skill_graph, session  # noqa
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("✅ All tables created / verified")

    # Seed the demo user so the frontend works out of the box
    from backend.models.user import User
    from sqlalchemy import select
    async with AsyncSessionLocal() as db:
        existing = await db.execute(select(User).where(User.id == "demo-user"))
        if existing.scalar_one_or_none() is None:
            demo = User(
                id="demo-user",
                username="builder",
                email="builder@local.dev",
                learning_style="project-first",
                current_focus="web dev",
                level=3,
                total_xp=450,
                streak_days=5,
                session_count=12,
                character_stage=1,
            )
            db.add(demo)
            await db.commit()
            logger.info("✅ Demo user seeded (id=demo-user)")


async def get_db():
    """FastAPI dependency — yields an async DB session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
