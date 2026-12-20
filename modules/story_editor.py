"""AI-assisted story revisions using Gemini."""

from __future__ import annotations

from modules.gemini_service import generate_text
from modules.story_generator import StoryResult, parse_title_and_story

EDIT_INSTRUCTIONS = {
    "Change the story tone": "Rewrite the story in a {tone} tone while preserving plot and characters.",
    "Expand the story": "Expand the story with richer scenes, dialogue, and sensory detail. Keep the same plot.",
    "Shorten the story": "Tighten the story. Cut repetition while keeping the core plot, climax, and ending.",
    "Improve grammar and vocabulary": "Edit for grammar, flow, and stronger word choice. Do not change the plot.",
    "Rewrite the ending": "Keep the beginning and middle, then write a new, satisfying ending.",
    "Add more descriptive details": "Keep the plot, but add vivid sensory description and atmosphere.",
    "Generate an alternative version": "Write an alternate version of the same premise with a fresh twist.",
}


def edit_story(
    result: StoryResult,
    action: str,
    *,
    tone: str | None = None,
    custom_instruction: str = "",
) -> StoryResult:
    if not result.story.strip():
        raise ValueError("There is no story to edit yet.")

    if action not in EDIT_INSTRUCTIONS and not custom_instruction.strip():
        raise ValueError("Choose an editing action or provide custom instructions.")

    instruction = EDIT_INSTRUCTIONS.get(action, "Revise the story according to the user request.")
    if "{tone}" in instruction:
        instruction = instruction.format(tone=tone or result.tone or "the selected")

    extra = ""
    if custom_instruction.strip():
        extra = f"\nAdditional instructions from the author: {custom_instruction.strip()}\n"

    prompt = (
        f"{instruction}\n"
        f"{extra}\n"
        "Return `Title: ...` on the first line and the full revised story after that.\n"
        "Do not summarize; return the complete story text.\n\n"
        f"Current title: {result.title}\n\n"
        f"Current story:\n{result.story}"
    )
    raw = generate_text(prompt, max_output_tokens=2200, temperature=0.8)
    title, story = parse_title_and_story(raw, fallback_title=result.title)
    return StoryResult(
        title=title,
        story=story,
        captions=list(result.captions),
        outline=result.outline,
        genre=result.genre,
        tone=tone or result.tone,
        length=result.length,
        style=result.style,
        mode=result.mode,
    )
