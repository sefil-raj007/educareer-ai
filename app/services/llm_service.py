"""Unified optional LLM service supporting Google Gemini, OpenAI, and offline fallback."""

from __future__ import annotations

import logging
from typing import Optional
import httpx

from app.config import settings

logger = logging.getLogger(__name__)


async def generate_llm_response(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.4,
    max_tokens: int = 700,
) -> tuple[Optional[str], str]:
    """
    Generate an AI response using the configured LLM provider.

    Returns (response_text, provider_used). If no API key is configured or the
    request fails, returns (None, "offline") so callers seamlessly fall back
    to deterministic local ML/NLP engines.
    """
    provider = settings.active_llm_provider
    if provider == "gemini":
        text = await _call_gemini(system_prompt, user_prompt, temperature, max_tokens)
        if text:
            return text, f"gemini ({settings.gemini_model})"
    elif provider == "openai":
        text = await _call_openai(system_prompt, user_prompt, temperature, max_tokens)
        if text:
            return text, f"openai ({settings.openai_model})"

    return None, "offline (local ML/NLP engine)"


async def _call_gemini(
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    max_tokens: int,
) -> Optional[str]:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        },
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            candidates = data.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                return "".join(p.get("text", "") for p in parts).strip() or None
    except Exception as exc:
        logger.warning("Gemini API call failed, falling back to local engine: %s", exc)
    return None


async def _call_openai(
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    max_tokens: int,
) -> Optional[str]:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.openai_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", "").strip() or None
    except Exception as exc:
        logger.warning("OpenAI API call failed, falling back to local engine: %s", exc)
    return None
