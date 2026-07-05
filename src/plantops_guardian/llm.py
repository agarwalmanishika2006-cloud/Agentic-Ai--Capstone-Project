"""Optional LLM wording layer; engineering decisions remain deterministic."""

from __future__ import annotations

import json
import os
from typing import Any


class NarrativeModel:
    def __init__(self, provider: str = "auto") -> None:
        self.provider = provider
        self.model = self._build(provider)

    @staticmethod
    def _build(provider: str):
        if provider == "offline":
            return None
        selected = provider
        if selected == "auto":
            selected = "openai" if os.getenv("OPENAI_API_KEY") else "groq" if os.getenv("GROQ_API_KEY") else "offline"
        try:
            if selected == "openai":
                from langchain_openai import ChatOpenAI

                return ChatOpenAI(
                    model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
                    temperature=0,
                    timeout=30,
                    max_retries=1,
                )
            if selected == "groq":
                from langchain_groq import ChatGroq

                return ChatGroq(
                    model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
                    temperature=0,
                    timeout=30,
                    max_retries=1,
                )
        except (ImportError, ValueError):
            return None
        return None

    def explain(self, role: str, payload: dict[str, Any], fallback: str) -> str:
        if self.model is None:
            return fallback
        prompt = (
            "You are the " + role + " in an industrial incident-response workflow. "
            "Write a concise engineering summary using only the supplied JSON evidence. "
            "Do not invent measurements, causes, standards, or actions. State uncertainty plainly.\n\n"
            + json.dumps(payload, indent=2, default=str)
        )
        try:
            response = self.model.invoke(prompt)
            text = getattr(response, "content", "")
            return str(text).strip() or fallback
        except Exception:
            return fallback

