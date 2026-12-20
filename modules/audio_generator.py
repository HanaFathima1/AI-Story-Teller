"""Text-to-speech conversion with gTTS."""

from __future__ import annotations

import io
import re

from gtts import gTTS

VOICE_OPTIONS = {
    "US English": {"lang": "en", "tld": "com", "slow": False},
    "British English": {"lang": "en", "tld": "co.uk", "slow": False},
    "Australian English": {"lang": "en", "tld": "com.au", "slow": False},
    "Indian English": {"lang": "en", "tld": "co.in", "slow": False},
    "Slow reading": {"lang": "en", "tld": "com", "slow": True},
}

# gTTS request size is limited; keep a practical cap.
MAX_CHARS = 4500


def _prepare_text(title: str, story: str) -> str:
    combined = f"{title}. {story}".strip()
    combined = re.sub(r"[#*_`>]+", "", combined)
    combined = re.sub(r"\s+", " ", combined)
    if len(combined) > MAX_CHARS:
        combined = combined[:MAX_CHARS].rsplit(" ", 1)[0]
        combined += ". The rest of the story was shortened for audio."
    return combined


def story_to_mp3(title: str, story: str, voice: str = "US English") -> bytes:
    text = _prepare_text(title, story)
    if not text:
        raise ValueError("Cannot create audio from an empty story.")

    options = VOICE_OPTIONS.get(voice, VOICE_OPTIONS["US English"])
    try:
        tts = gTTS(
            text=text,
            lang=options["lang"],
            tld=options["tld"],
            slow=options["slow"],
        )
        buffer = io.BytesIO()
        tts.write_to_fp(buffer)
        buffer.seek(0)
        data = buffer.read()
    except Exception as exc:
        raise RuntimeError(f"Audio generation failed: {exc}") from exc

    if not data:
        raise RuntimeError("Audio generation produced an empty file.")
    return data
