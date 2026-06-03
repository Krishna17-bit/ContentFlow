from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

from dotenv import load_dotenv

load_dotenv()


@dataclass
class AIStatus:
    configured: bool
    message: str


class AITextClient:
    def __init__(self) -> None:
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-pro").strip() or "gemini-2.5-pro"
        self.configured = bool(self.api_key)
        self.status = AIStatus(
            configured=self.configured,
            message="AI text engine configured" if self.configured else "Local template mode active",
        )

    def generate_json(self, prompt: str, fallback: dict[str, Any]) -> dict[str, Any]:
        if not self.configured:
            return fallback
        try:
            import google.generativeai as genai

            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(prompt)
            text = getattr(response, "text", "") or ""
            return _extract_json(text, fallback)
        except Exception as exc:
            data = dict(fallback)
            data["ai_warning"] = f"AI generation failed, using local fallback: {exc}"
            return data

    def generate_text(self, prompt: str, fallback: str) -> str:
        if not self.configured:
            return fallback
        try:
            import google.generativeai as genai

            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel(self.model_name)
            response = model.generate_content(prompt)
            text = getattr(response, "text", "") or ""
            return text.strip() or fallback
        except Exception as exc:
            return f"{fallback}\n\nAI generation failed, using local fallback: {exc}"


def _extract_json(text: str, fallback: dict[str, Any]) -> dict[str, Any]:
    cleaned = text.strip()
    if "```json" in cleaned:
        cleaned = cleaned.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in cleaned:
        cleaned = cleaned.split("```", 1)[1].split("```", 1)[0].strip()
    try:
        obj = json.loads(cleaned)
        return obj if isinstance(obj, dict) else fallback
    except Exception:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            try:
                obj = json.loads(cleaned[start : end + 1])
                return obj if isinstance(obj, dict) else fallback
            except Exception:
                pass
    data = dict(fallback)
    data["raw_ai_output"] = text[:4000]
    return data
