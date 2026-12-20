"""Paginated PDF export for generated stories."""

from __future__ import annotations

import io
import textwrap

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

PAGE_WIDTH, PAGE_HEIGHT = letter
LEFT = 54
RIGHT = 54
TOP = 64
BOTTOM = 54
LINE_HEIGHT = 16
CHARS_PER_LINE = 92


def _wrap(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines() or [""]:
        if not raw.strip():
            lines.append("")
            continue
        wrapped = textwrap.wrap(
            raw,
            width=CHARS_PER_LINE,
            break_long_words=True,
            replace_whitespace=False,
        )
        lines.extend(wrapped or [""])
    return lines


def story_to_pdf(
    title: str,
    story: str,
    *,
    genre: str = "",
    tone: str = "",
    captions: list[str] | None = None,
) -> bytes:
    if not story.strip():
        raise ValueError("Cannot export an empty story.")

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    pdf.setTitle(title or "AI Story Teller")

    y = PAGE_HEIGHT - TOP

    def new_page() -> None:
        nonlocal y
        pdf.showPage()
        y = PAGE_HEIGHT - TOP

    def ensure_space(needed: float = LINE_HEIGHT) -> None:
        nonlocal y
        if y - needed < BOTTOM:
            new_page()

    def draw_line(text: str, font: str = "Times-Roman", size: int = 12) -> None:
        nonlocal y
        ensure_space()
        pdf.setFont(font, size)
        pdf.setFillColorRGB(0.12, 0.10, 0.08)
        pdf.drawString(LEFT, y, text)
        y -= LINE_HEIGHT

    pdf.setFont("Times-Bold", 20)
    pdf.setFillColorRGB(0.22, 0.14, 0.08)
    for heading_line in textwrap.wrap(title or "Untitled Story", width=48) or ["Untitled Story"]:
        ensure_space(24)
        pdf.drawString(LEFT, y, heading_line)
        y -= 24

    y -= 6
    meta_bits = [bit for bit in (genre, tone) if bit]
    if meta_bits:
        draw_line("  ·  ".join(meta_bits), font="Times-Italic", size=11)
        y -= 8

    if captions:
        draw_line("Image captions", font="Times-Bold", size=12)
        for index, caption in enumerate(captions, start=1):
            for line in _wrap(f"{index}. {caption}"):
                draw_line(line, font="Times-Italic", size=11)
        y -= 10

    draw_line("Story", font="Times-Bold", size=13)
    y -= 4
    for line in _wrap(story):
        draw_line(line)

    pdf.save()
    buffer.seek(0)
    return buffer.read()
