"""Modular LLM Provider Abstraction.

Supports:
1. Local Ollama (when configured and reachable).
2. Configurable External OpenAI-compatible provider (via env vars; never hardcoded).
3. Graceful grounded fallback when no LLM server is available — preventing crashes
   and keeping the demo 100% functional using verified RAG context.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any
import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


@dataclass
class LLMGenerationResult:
    text: str | None
    mode_used: str  # ollama | openai_compatible | fallback
    error: str | None = None


class LLMProvider:
    def __init__(self) -> None:
        self.settings = get_settings()

    def get_status(self) -> dict[str, Any]:
        """Inspect configured LLM provider status without leaking secrets."""
        mode = self.settings.llm_provider.lower()
        ollama_reachable = False
        if mode in ("auto", "ollama"):
            try:
                resp = httpx.get(f"{self.settings.ollama_base_url.rstrip('/')}/api/tags", timeout=1.5)
                ollama_reachable = resp.status_code == 200
            except Exception:
                ollama_reachable = False

        external_configured = bool(self.settings.external_llm_api_key.strip())
        active_mode = "fallback"
        if mode == "ollama" and ollama_reachable:
            active_mode = "ollama"
        elif mode == "openai_compatible" and external_configured:
            active_mode = "openai_compatible"
        elif mode == "auto":
            if ollama_reachable:
                active_mode = "ollama"
            elif external_configured:
                active_mode = "openai_compatible"
            else:
                active_mode = "fallback"

        return {
            "configured_provider": mode,
            "active_mode": active_mode,
            "ollama_url": self.settings.ollama_base_url,
            "ollama_model": self.settings.ollama_model,
            "ollama_reachable": ollama_reachable,
            "external_configured": external_configured,
            "external_model": self.settings.external_llm_model if external_configured else None,
            "fallback_available": True,
        }

    def generate(
        self,
        system_prompt: str,
        messages: list[dict[str, str]],
    ) -> LLMGenerationResult:
        mode = self.settings.llm_provider.lower()

        if mode in ("auto", "ollama"):
            result = self._try_ollama(system_prompt, messages)
            if result.text:
                return result
            if mode == "ollama":
                return LLMGenerationResult(text=None, mode_used="fallback", error=result.error)

        if mode in ("auto", "openai_compatible") and self.settings.external_llm_api_key.strip():
            result = self._try_openai_compatible(system_prompt, messages)
            if result.text:
                return result
            return LLMGenerationResult(text=None, mode_used="fallback", error=result.error)

        return LLMGenerationResult(
            text=None,
            mode_used="fallback",
            error="No live LLM server reachable; using verified grounded fallback engine.",
        )

    def _try_ollama(self, system_prompt: str, messages: list[dict[str, str]]) -> LLMGenerationResult:
        url = f"{self.settings.ollama_base_url.rstrip('/')}/api/chat"
        payload = {
            "model": self.settings.ollama_model,
            "stream": False,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
            "options": {"temperature": 0.3},
        }
        try:
            resp = httpx.post(url, json=payload, timeout=min(self.settings.llm_timeout_seconds, 12))
            if resp.status_code == 200:
                data = resp.json()
                content = (data.get("message") or {}).get("content", "").strip()
                if content:
                    return LLMGenerationResult(text=content, mode_used="ollama")
            return LLMGenerationResult(text=None, mode_used="fallback", error=f"Ollama status {resp.status_code}")
        except Exception as exc:
            logger.info("Ollama unavailable (%s); falling back gracefully.", exc)
            return LLMGenerationResult(text=None, mode_used="fallback", error=str(exc))

    def _try_openai_compatible(self, system_prompt: str, messages: list[dict[str, str]]) -> LLMGenerationResult:
        url = f"{self.settings.external_llm_base_url.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.external_llm_api_key.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.settings.external_llm_model,
            "temperature": 0.3,
            "messages": [{"role": "system", "content": system_prompt}, *messages],
        }
        try:
            resp = httpx.post(url, json=payload, headers=headers, timeout=self.settings.llm_timeout_seconds)
            if resp.status_code == 200:
                data = resp.json()
                choices = data.get("choices") or []
                if choices:
                    content = (choices[0].get("message") or {}).get("content", "").strip()
                    if content:
                        return LLMGenerationResult(text=content, mode_used="openai_compatible")
            return LLMGenerationResult(text=None, mode_used="fallback", error=f"External LLM status {resp.status_code}")
        except Exception as exc:
            logger.warning("External LLM request failed (%s); falling back gracefully.", exc)
            return LLMGenerationResult(text=None, mode_used="fallback", error=str(exc))
