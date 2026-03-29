"""
AI Router
==========
Unified AI client with provider routing:
  Priority: Groq (free) → OpenRouter (free models) → Local (Ollama) → Mock

All providers use the OpenAI-compatible /v1/chat/completions API,
so switching is seamless — same request format for all.

Usage:
    from backend.services.ai_router import ai_chat

    response = await ai_chat(
        system_prompt="You are...",
        messages=[{"role": "user", "content": "Hello"}],
        max_tokens=1000,
    )
"""

import logging
import json
import httpx
from typing import Optional

from backend.config import settings

logger = logging.getLogger(__name__)


class AIRouter:
    """
    Routes AI requests across providers with automatic fallback.
    Uses OpenAI-compatible /v1/chat/completions for all providers.
    """

    def __init__(self):
        self._providers = self._build_providers()

    def _build_providers(self) -> list[dict]:
        """Build the ordered list of available providers."""
        providers = []

        for name in settings.AI_PROVIDER_PRIORITY:
            if name == "groq" and settings.GROQ_API_KEY:
                providers.append({
                    "name": "groq",
                    "base_url": settings.GROQ_BASE_URL,
                    "api_key": settings.GROQ_API_KEY,
                    "model": settings.GROQ_MODEL,
                    "headers": {
                        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                        "Content-Type": "application/json",
                    },
                })
            elif name == "openrouter" and settings.OPENROUTER_API_KEY:
                providers.append({
                    "name": "openrouter",
                    "base_url": settings.OPENROUTER_BASE_URL,
                    "api_key": settings.OPENROUTER_API_KEY,
                    "model": settings.OPENROUTER_MODEL,
                    "headers": {
                        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://mentorapp.dev",
                        "X-Title": "MentorApp",
                    },
                })
            elif name == "local" and settings.LOCAL_AI_BASE_URL:
                providers.append({
                    "name": "local",
                    "base_url": settings.LOCAL_AI_BASE_URL,
                    "api_key": "ollama",   # Ollama doesn't need a real key
                    "model": settings.LOCAL_AI_MODEL,
                    "headers": {
                        "Authorization": "Bearer ollama",
                        "Content-Type": "application/json",
                    },
                })

        if not providers:
            logger.warning(
                "⚠️  No AI provider configured. "
                "Set GROQ_API_KEY in .env for free AI. "
                "Falling back to mock responses."
            )
        else:
            names = [p["name"] for p in providers]
            logger.info(f"AI providers loaded: {names} (priority order)")

        return providers

    async def chat(
        self,
        system_prompt: str,
        messages: list[dict],
        max_tokens: int = 1024,
        temperature: float = None,
        json_mode: bool = False,
    ) -> str:
        """
        Send a chat completion request, trying each provider in order.

        Args:
            system_prompt: The system instruction for the model
            messages: List of {role, content} dicts (conversation history)
            max_tokens: Max tokens in the response
            temperature: Override default temperature
            json_mode: If True, request JSON output (supported by Groq/OpenRouter)

        Returns:
            Response text string. Falls back to mock if all providers fail.
        """
        if temperature is None:
            temperature = settings.AI_TEMPERATURE

        full_messages = [{"role": "system", "content": system_prompt}] + messages

        for provider in self._providers:
            try:
                result = await self._call_provider(
                    provider=provider,
                    messages=full_messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    json_mode=json_mode,
                )
                logger.debug(f"AI response from {provider['name']}: OK")
                return result
            except Exception as e:
                logger.warning(f"Provider {provider['name']} failed: {e} — trying next")
                continue

        logger.error("All AI providers failed — returning mock response")
        return "[AI temporarily unavailable — all providers failed. Check your API keys in .env]"

    async def _call_provider(
        self,
        provider: dict,
        messages: list[dict],
        max_tokens: int,
        temperature: float,
        json_mode: bool,
    ) -> str:
        """Make the actual HTTP request to a provider's OpenAI-compatible endpoint."""
        payload = {
            "model": provider["model"],
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{provider['base_url']}/chat/completions",
                headers=provider["headers"],
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    def active_provider(self) -> Optional[str]:
        """Return the name of the first available provider, or None."""
        return self._providers[0]["name"] if self._providers else None

    def status(self) -> dict:
        """Return provider configuration status for health checks."""
        return {
            "active_provider": self.active_provider(),
            "providers_configured": [p["name"] for p in self._providers],
            "groq_configured": bool(settings.GROQ_API_KEY),
            "openrouter_configured": bool(settings.OPENROUTER_API_KEY),
            "local_configured": bool(settings.LOCAL_AI_BASE_URL),
        }


# Singleton — import this everywhere
ai_router = AIRouter()


async def ai_chat(
    system_prompt: str,
    messages: list[dict],
    max_tokens: int = 1024,
    temperature: float = None,
    json_mode: bool = False,
) -> str:
    """Convenience wrapper around the singleton AI router."""
    return await ai_router.chat(
        system_prompt=system_prompt,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
        json_mode=json_mode,
    )
