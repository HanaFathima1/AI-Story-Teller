"""Gemini API initialization and text generation using the google-genai SDK."""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

DEFAULT_MODEL = "gemini-2.5-flash"


class GeminiConfigError(RuntimeError):
    """Raised when the Gemini client cannot be created."""


def get_api_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise GeminiConfigError(
            "GEMINI_API_KEY is not set. Copy .env.example to .env and add your "
            "Google AI Studio API key, or export GEMINI_API_KEY in your shell."
        )
    return key


@lru_cache(maxsize=1)
def get_client() -> genai.Client:
    return genai.Client(api_key=get_api_key())


def generate_text(
    prompt: str,
    *,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.9,
    top_p: float = 0.95,
    max_output_tokens: int = 2048,
    system_instruction: str | None = None,
) -> str:
    """Generate text from Gemini and return the response body."""
    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    config = types.GenerateContentConfig(
        temperature=temperature,
        top_p=top_p,
        max_output_tokens=max_output_tokens,
        system_instruction=system_instruction,
    )

    try:
        response = get_client().models.generate_content(
            model=model,
            contents=prompt,
            config=config,
        )
    except GeminiConfigError:
        raise
    except Exception as exc:
        raise RuntimeError(f"Gemini request failed: {exc}") from exc

    text = getattr(response, "text", None)
    if not text or not str(text).strip():
        finish = None
        try:
            finish = response.candidates[0].finish_reason
        except Exception:
            finish = None
        reason = f" (finish reason: {finish})" if finish else ""
        raise RuntimeError(
            f"Gemini returned an empty response{reason}. "
            "Try a different prompt or check safety filters."
        )
    return str(text).strip()
