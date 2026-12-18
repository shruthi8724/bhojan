from dataclasses import dataclass
from typing import Dict, List, Optional

import httpx

from app.core.config import settings


@dataclass
class LLMResponse:
    text: str
    ai_used: bool
    fallback_used: bool
    provider: str
    error: Optional[str] = None


class LLMService:
    """
    Configurable AI integration service for BHOJAN & AMMU.
    Supports OpenAI-compatible and Google Gemini REST endpoints via environment variables.
    Always falls back transparently to deterministic logic when no API key is configured.
    """

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback_text: str,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> LLMResponse:
        provider = settings.LLM_PROVIDER.strip().lower()
        api_key = settings.LLM_API_KEY.strip()

        if not settings.ai_enabled or provider in ("", "none", "disabled"):
            return LLMResponse(
                text=fallback_text,
                ai_used=False,
                fallback_used=True,
                provider="deterministic_fallback",
            )

        try:
            if provider in ("openai", "openai_compatible"):
                text = self._call_openai_compatible(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    history=history or [],
                    api_key=api_key,
                )
                return LLMResponse(
                    text=text,
                    ai_used=True,
                    fallback_used=False,
                    provider=provider,
                )
            if provider == "gemini":
                text = self._call_gemini(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    history=history or [],
                    api_key=api_key,
                )
                return LLMResponse(
                    text=text,
                    ai_used=True,
                    fallback_used=False,
                    provider="gemini",
                )

            return LLMResponse(
                text=fallback_text,
                ai_used=False,
                fallback_used=True,
                provider="deterministic_fallback",
                error=f"Unsupported LLM_PROVIDER '{provider}'; using deterministic fallback.",
            )
        except Exception as exc:
            return LLMResponse(
                text=fallback_text,
                ai_used=False,
                fallback_used=True,
                provider="deterministic_fallback",
                error=f"LLM request failed ({type(exc).__name__}); using deterministic fallback.",
            )

    def _call_openai_compatible(
        self,
        system_prompt: str,
        user_prompt: str,
        history: List[Dict[str, str]],
        api_key: str,
    ) -> str:
        base_url = settings.LLM_BASE_URL.strip().rstrip("/") or "https://api.openai.com/v1"
        url = f"{base_url}/chat/completions"
        messages = [{"role": "system", "content": system_prompt}]
        for msg in history[-8:]:
            if msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": user_prompt})

        with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = client.post(
                url,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.LLM_MODEL or "gpt-4o-mini",
                    "messages": messages,
                    "temperature": 0.4,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()

    def _call_gemini(
        self,
        system_prompt: str,
        user_prompt: str,
        history: List[Dict[str, str]],
        api_key: str,
    ) -> str:
        model = settings.LLM_MODEL or "gemini-2.0-flash"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            f"?key={api_key}"
        )
        contents = []
        for msg in history[-8:]:
            role = "model" if msg.get("role") == "assistant" else "user"
            if msg.get("content"):
                contents.append({"role": role, "parts": [{"text": msg["content"]}]})
        contents.append({"role": "user", "parts": [{"text": user_prompt}]})

        with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = client.post(
                url,
                headers={"Content-Type": "application/json"},
                json={
                    "system_instruction": {"parts": [{"text": system_prompt}]},
                    "contents": contents,
                    "generationConfig": {"temperature": 0.4},
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()


llm_service = LLMService()
