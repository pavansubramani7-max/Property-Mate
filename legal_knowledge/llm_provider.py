"""Configurable multi-provider LLM client for LEGIT AI with explicit consent & honest offline fallback."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Generator, List

import httpx


@dataclass(frozen=True)
class ProviderStatus:
    active_provider: str
    cloud_configured: bool
    ollama_configured: bool
    available_providers: List[str]
    disclosure: str


def _env_flag(name: str, default: bool = False) -> bool:
    val = os.getenv(name, "").strip().lower()
    if not val:
        return default
    return val in {"1", "true", "yes", "on"}


def get_provider_status() -> ProviderStatus:
    """Inspect server-side credentials honestly without ever exposing secrets."""
    avail: List[str] = ["local_grounded"]
    if os.getenv("GEMINI_API_KEY", "").strip():
        avail.append("gemini")
    if os.getenv("OPENAI_API_KEY", "").strip():
        avail.append("openai")
    if os.getenv("ANTHROPIC_API_KEY", "").strip():
        avail.append("anthropic")
    ollama_url = os.getenv("OLLAMA_BASE_URL", "").strip()
    if ollama_url:
        avail.append("ollama")

    preferred = os.getenv("LEGIT_AI_PROVIDER", "").strip().lower()
    if preferred and preferred in avail:
        active = preferred
    elif "gemini" in avail:
        active = "gemini"
    elif "openai" in avail:
        active = "openai"
    elif "anthropic" in avail:
        active = "anthropic"
    elif "ollama" in avail:
        active = "ollama"
    else:
        active = "local_grounded"

    cloud_ok = any(p in avail for p in ("gemini", "openai", "anthropic"))
    if not cloud_ok and not ollama_url:
        disclosure = (
            "Running on LEGIT AI local reasoning, BM25/TF-IDF/KG retrieval & calibrated ML engines. "
            "No external cloud LLM API key is configured on the server; configure GEMINI_API_KEY, "
            "OPENAI_API_KEY, ANTHROPIC_API_KEY, or OLLAMA_BASE_URL to enable external general synthesis."
        )
    else:
        disclosure = f"Configured backend providers: {', '.join(avail)} (external calls require explicit session consent)."

    return ProviderStatus(
        active_provider=active,
        cloud_configured=cloud_ok,
        ollama_configured=bool(ollama_url),
        available_providers=avail,
        disclosure=disclosure,
    )


def call_llm_provider(
    *,
    system_prompt: str,
    user_prompt: str,
    external_ai_consent: bool = False,
    history: List[Dict[str, str]] | None = None,
    timeout_seconds: float = 20.0,
) -> Dict[str, Any]:
    """Execute a real external/local model request only when configured AND consented."""
    st_info = get_provider_status()
    provider = st_info.active_provider

    # Explicit privacy gate: block cloud API calls unless external_ai_consent=True
    if provider in {"gemini", "openai", "anthropic"} and not external_ai_consent:
        return {
            "ok": False,
            "provider_used": "local_grounded",
            "text": "",
            "reason": "External cloud AI call skipped because explicit external processing permission is disabled.",
        }

    if provider == "local_grounded":
        return {
            "ok": False,
            "provider_used": "local_grounded",
            "text": "",
            "reason": st_info.disclosure,
        }

    messages = [{"role": m["role"], "content": m["content"]} for m in (history or [])[-6:]]
    messages.append({"role": "user", "content": user_prompt})

    for attempt in range(2):
        try:
            with httpx.Client(timeout=timeout_seconds) as client:
                if provider == "openai":
                    key = os.getenv("OPENAI_API_KEY", "").strip()
                    model = os.getenv("LEGIT_AI_MODEL", "gpt-4o-mini").strip()
                    r = client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                        json={
                            "model": model,
                            "messages": [{"role": "system", "content": system_prompt}, *messages],
                            "temperature": 0.2,
                        },
                    )
                    r.raise_for_status()
                    txt = r.json()["choices"][0]["message"]["content"]
                    return {"ok": True, "provider_used": f"openai:{model}", "text": txt, "reason": ""}

                if provider == "gemini":
                    key = os.getenv("GEMINI_API_KEY", "").strip()
                    model = os.getenv("LEGIT_AI_MODEL", "gemini-2.5-flash").strip()
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
                    r = client.post(
                        url,
                        json={
                            "systemInstruction": {"parts": [{"text": system_prompt}]},
                            "contents": [
                                {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                                for m in messages
                            ],
                            "generationConfig": {"temperature": 0.2},
                        },
                    )
                    r.raise_for_status()
                    cand = r.json().get("candidates", [{}])[0]
                    parts = cand.get("content", {}).get("parts", [])
                    txt = "".join(p.get("text", "") for p in parts)
                    return {"ok": True, "provider_used": f"gemini:{model}", "text": txt, "reason": ""}

                if provider == "anthropic":
                    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
                    model = os.getenv("LEGIT_AI_MODEL", "claude-3-5-sonnet-latest").strip()
                    r = client.post(
                        "https://api.anthropic.com/v1/messages",
                        headers={
                            "x-api-key": key,
                            "anthropic-version": "2023-06-01",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": model,
                            "max_tokens": 1400,
                            "system": system_prompt,
                            "messages": messages,
                        },
                    )
                    r.raise_for_status()
                    blocks = r.json().get("content", [])
                    txt = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
                    return {"ok": True, "provider_used": f"anthropic:{model}", "text": txt, "reason": ""}

                if provider == "ollama":
                    base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
                    model = os.getenv("LEGIT_AI_MODEL", "llama3.1").strip()
                    r = client.post(
                        f"{base}/api/chat",
                        json={
                            "model": model,
                            "stream": False,
                            "messages": [{"role": "system", "content": system_prompt}, *messages],
                        },
                    )
                    r.raise_for_status()
                    txt = r.json().get("message", {}).get("content", "")
                    return {"ok": True, "provider_used": f"ollama:{model}", "text": txt, "reason": ""}
        except Exception as exc:
            if attempt == 0:
                time.sleep(0.5)
                continue
            return {
                "ok": False,
                "provider_used": "local_grounded",
                "text": "",
                "reason": f"Provider {provider} call unavailable ({type(exc).__name__}); served by local grounded engine.",
            }

    return {"ok": False, "provider_used": "local_grounded", "text": "", "reason": st_info.disclosure}


def stream_text_tokens(text: str, chunk_words: int = 4) -> Generator[str, None, None]:
    """Stream any structured response progressively as real incremental text tokens."""
    tokens = text.split(" ")
    buf: List[str] = []
    for i, tok in enumerate(tokens):
        buf.append(tok)
        if len(buf) >= chunk_words or i == len(tokens) - 1:
            piece = " ".join(buf)
            if i < len(tokens) - 1:
                piece += " "
            yield piece
            buf = []
