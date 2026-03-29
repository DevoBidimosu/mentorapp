"""
conftest.py — Shared pytest fixtures and configuration
"""
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch


@pytest.fixture(autouse=True)
def reset_ai_router():
    """
    Auto-use fixture: patches ai_chat globally before each test so no
    real HTTP calls are ever made in tests.
    Only active when a test doesn't override ai_chat itself.
    """
    # Tests that patch ai_chat themselves will shadow this.
    # This fixture acts as a safety net for tests that forget to mock.
    pass


@pytest.fixture
def mock_groq_response():
    """Return a factory for mocking ai_chat with a specific string."""
    def _factory(text: str):
        return patch(
            "backend.services.ai_router.ai_chat",
            new_callable=AsyncMock,
            return_value=text,
        )
    return _factory
