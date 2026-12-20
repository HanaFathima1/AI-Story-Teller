"""Text, single-image, and multi-image story generation."""

from __future__ import annotations

from dataclasses import dataclass, field

from PIL import Image

from modules.gemini_service import generate_text
from modules.image_captioning import caption_image, caption_images

LENGTH_GUIDE = {
    "Short (100-200 words)": {
        "range": "100-200 words",
        "max_tokens": 700,
    },
    "Medium (300-500 words)": {
        "range": "300-500 words",
        "max_tokens": 1400,
    },
    "Long (500-1000 words)": {
        "range": "500-1000 words",
        "max_tokens": 2200,
    },
}

WRITER_SYSTEM = (
    "You are a skilled fiction writer. Write original, vivid stories with a clear "
    "title, introduction, rising action, climax, and conclusion. Keep characters "
    "and tense consistent. Avoid graphic sexual content involving minors and "
    "avoid providing instructions for real-world harm."
)


@dataclass
class StoryResult:
    title: str
    story: str
    captions: list[str] = field(default_factory=list)
    outline: str = ""
    genre: str = ""
    tone: str = ""
    length: str = ""
    style: str = ""
    mode: str = ""


def parse_title_and_story(raw: str, fallback_title: str = "Untitled Story") -> tuple[str, str]:
    title = fallback_title
    body = raw.strip()
    lines = body.splitlines()
    if lines and lines[0].lower().startswith("title:"):
        title = lines[0].split(":", 1)[1].strip().strip('"') or fallback_title
        rest = "\n".join(lines[1:]).strip()
        if rest.lower().startswith("story:"):
            rest = rest.split(":", 1)[1].lstrip()
        body = rest or body
    elif lines and lines[0].startswith("# "):
        title = lines[0][2:].strip() or fallback_title
        body = "\n".join(lines[1:]).strip() or body
    return title, body


def _story_constraints(genre: str, tone: str, length_label: str, style: str | None) -> str:
    length = LENGTH_GUIDE.get(length_label, LENGTH_GUIDE["Medium (300-500 words)"])
    style_line = f"- Writing style: {style}\n" if style else ""
    return (
        f"- Genre: {genre}\n"
        f"- Tone: {tone}\n"
        f"{style_line}"
        f"- Length: approximately {length['range']}\n"
        "- Include a fitting title on the first line as `Title: ...`\n"
        "- Then write the story (do not repeat the Title: prefix in the body)\n"
        "- Structure: introduction, main storyline, climax, conclusion\n"
    )


def generate_from_prompt(
    prompt: str,
    *,
    genre: str,
    tone: str,
    length_label: str,
    style: str = "Narrative",
) -> StoryResult:
    idea = prompt.strip()
    if not idea:
        raise ValueError("Enter a story idea before generating.")

    length = LENGTH_GUIDE.get(length_label, LENGTH_GUIDE["Medium (300-500 words)"])
    full_prompt = (
        "Write an engaging short story from this idea:\n"
        f"{idea}\n\n"
        "Follow these constraints:\n"
        f"{_story_constraints(genre, tone, length_label, style)}"
    )
    raw = generate_text(
        full_prompt,
        max_output_tokens=length["max_tokens"],
        system_instruction=WRITER_SYSTEM,
    )
    title, story = parse_title_and_story(raw)
    return StoryResult(
        title=title,
        story=story,
        genre=genre,
        tone=tone,
        length=length_label,
        style=style,
        mode="text",
    )


def generate_from_image(
    image: Image.Image,
    *,
    genre: str,
    tone: str,
    length_label: str,
    extra_prompt: str = "",
) -> StoryResult:
    caption = caption_image(image)
    length = LENGTH_GUIDE.get(length_label, LENGTH_GUIDE["Medium (300-500 words)"])
    extra = f"\nAdditional user direction: {extra_prompt.strip()}\n" if extra_prompt.strip() else ""
    full_prompt = (
        "Write a short story inspired by this scene description from an image:\n"
        f"{caption}\n"
        f"{extra}\n"
        "The story should feel grounded in the scene while remaining imaginative.\n"
        "Follow these constraints:\n"
        f"{_story_constraints(genre, tone, length_label, None)}"
    )
    raw = generate_text(
        full_prompt,
        max_output_tokens=length["max_tokens"],
        system_instruction=WRITER_SYSTEM,
    )
    title, story = parse_title_and_story(raw)
    return StoryResult(
        title=title,
        story=story,
        captions=[caption],
        genre=genre,
        tone=tone,
        length=length_label,
        mode="image",
    )


def generate_from_images(
    images: list[Image.Image],
    *,
    genre: str,
    tone: str,
    length_label: str,
    chapter_count: int = 4,
    extra_prompt: str = "",
) -> StoryResult:
    if not images:
        raise ValueError("Upload at least one image for a multi-image story.")
    if chapter_count < 2 or chapter_count > 8:
        raise ValueError("Chapter count must be between 2 and 8.")

    captions = caption_images(images)
    caption_block = "\n".join(
        f"{index}. {caption}" for index, caption in enumerate(captions, start=1)
    )
    extra = f"\nAdditional user direction: {extra_prompt.strip()}\n" if extra_prompt.strip() else ""
    length = LENGTH_GUIDE.get(length_label, LENGTH_GUIDE["Medium (300-500 words)"])

    outline_prompt = (
        f"Using these numbered scene descriptions from images, create a "
        f"{chapter_count}-chapter story outline in the {genre} genre with a {tone} tone.\n"
        "Treat the scenes as sequential beats in one narrative. Invent consistent "
        "characters, a point of view, and tense that can persist across chapters.\n"
        "Each chapter needs a title and a 2-3 sentence summary that clearly uses "
        "the corresponding scene(s).\n\n"
        f"Scenes:\n{caption_block}\n"
        f"{extra}\n"
        "Outline:"
    )
    outline = generate_text(
        outline_prompt,
        max_output_tokens=1200,
        temperature=0.7,
        system_instruction=WRITER_SYSTEM,
    )

    chapters: list[str] = []
    previous = ""
    per_chapter_tokens = max(500, length["max_tokens"] // max(chapter_count - 1, 1))
    for index in range(1, chapter_count + 1):
        chapter_prompt = (
            f"Write Chapter {index} of {chapter_count} for this story.\n"
            f"Genre: {genre}. Tone: {tone}. Target length: {length['range']} for this chapter.\n"
            "Keep POV, tense, and character names consistent with the outline and prior chapters.\n"
            "Use vivid details and a clear transition into the next chapter unless this is the last chapter.\n\n"
            f"Outline:\n{outline}\n\n"
            f"Scene captions:\n{caption_block}\n\n"
        )
        if previous:
            chapter_prompt += (
                "Prior chapters (for continuity only — do not repeat them):\n"
                f"{previous[-4000:]}\n\n"
            )
        chapter_prompt += f"Now write Chapter {index} only, starting with `Chapter {index}: <title>`."
        chapter_text = generate_text(
            chapter_prompt,
            max_output_tokens=per_chapter_tokens,
            system_instruction=WRITER_SYSTEM,
        )
        chapters.append(chapter_text.strip())
        previous += f"\n\n{chapter_text.strip()}"

    story = "\n\n".join(chapters)
    title_prompt = (
        "Propose a single evocative title for this multi-chapter story. "
        "Return only the title, with no quotes or extra commentary.\n\n"
        f"Outline:\n{outline}"
    )
    title = generate_text(title_prompt, max_output_tokens=80, temperature=0.8)
    title = title.splitlines()[0].strip().strip('"')
    return StoryResult(
        title=title or "A Story in Chapters",
        story=story,
        captions=captions,
        outline=outline,
        genre=genre,
        tone=tone,
        length=length_label,
        mode="multi-image",
    )
