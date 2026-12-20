"""AI Story Teller — Streamlit frontend."""

from __future__ import annotations

import html
from pathlib import Path

import streamlit as st
from PIL import Image, UnidentifiedImageError

from modules.audio_generator import VOICE_OPTIONS, story_to_mp3
from modules.gemini_service import GeminiConfigError, get_api_key
from modules.pdf_generator import story_to_pdf
from modules.story_editor import EDIT_INSTRUCTIONS, edit_story
from modules.story_generator import (
    StoryResult,
    generate_from_image,
    generate_from_images,
    generate_from_prompt,
)

ROOT = Path(__file__).resolve().parent
STYLE_PATH = ROOT / "assets" / "styles.css"

GENRES = [
    "Fantasy",
    "Adventure",
    "Romance",
    "Mystery",
    "Science Fiction",
    "Horror",
    "Comedy",
    "Drama",
]
TONES = [
    "Whimsical",
    "Suspenseful",
    "Emotional",
    "Adventurous",
    "Humorous",
    "Romantic",
    "Mysterious",
    "Inspirational",
]
LENGTHS = [
    "Short (100-200 words)",
    "Medium (300-500 words)",
    "Long (500-1000 words)",
]
STYLES = ["Narrative", "First person", "Fairy tale", "Literary", "Journalistic"]
PAGES = [
    "Home",
    "Text-to-Story",
    "Image-to-Story",
    "Multi-Image-to-Story",
    "Story Editing",
    "About Project",
]


def load_css() -> None:
    if STYLE_PATH.exists():
        st.markdown(f"<style>{STYLE_PATH.read_text()}</style>", unsafe_allow_html=True)


def init_state() -> None:
    defaults = {
        "page": "Home",
        "current_result": None,
        "original_result": None,
        "audio_bytes": None,
        "audio_error": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def save_result(result: StoryResult, replace_original: bool = True) -> None:
    st.session_state.current_result = result
    if replace_original or st.session_state.original_result is None:
        st.session_state.original_result = StoryResult(
            title=result.title,
            story=result.story,
            captions=list(result.captions),
            outline=result.outline,
            genre=result.genre,
            tone=result.tone,
            length=result.length,
            style=result.style,
            mode=result.mode,
        )
    st.session_state.audio_bytes = None
    st.session_state.audio_error = None


def image_from_upload(uploaded) -> Image.Image:
    try:
        image = Image.open(uploaded)
        image.load()
        return image.convert("RGB")
    except UnidentifiedImageError as exc:
        raise ValueError(f"'{uploaded.name}' is not a supported image file.") from exc
    except Exception as exc:
        raise ValueError(f"Could not read '{uploaded.name}': {exc}") from exc


def customization_controls(include_style: bool = False, key_prefix: str = "main"):
    col1, col2 = st.columns(2)
    with col1:
        genre = st.selectbox("Genre", GENRES, key=f"{key_prefix}_genre")
        length = st.selectbox("Story length", LENGTHS, index=1, key=f"{key_prefix}_length")
    with col2:
        tone = st.selectbox("Tone", TONES, key=f"{key_prefix}_tone")
        style = None
        if include_style:
            style = st.selectbox("Writing style", STYLES, key=f"{key_prefix}_style")
    return genre, tone, length, style


def render_result(result: StoryResult) -> None:
    st.markdown('<div class="result-card">', unsafe_allow_html=True)
    st.markdown(
        f'<h2 class="story-title">{html.escape(result.title)}</h2>',
        unsafe_allow_html=True,
    )
    meta = " · ".join(part for part in [result.genre, result.tone, result.length, result.style] if part)
    if meta:
        st.caption(meta)

    if result.captions:
        st.markdown("**Image captions**")
        for index, caption in enumerate(result.captions, start=1):
            st.markdown(
                f'<div class="caption-chip"><strong>Image {index}:</strong> {html.escape(caption)}</div>',
                unsafe_allow_html=True,
            )

    if result.outline:
        with st.expander("Chapter outline"):
            st.write(result.outline)

    st.markdown(
        f'<div class="story-body">{html.escape(result.story)}</div>',
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

    st.subheader("Listen and export")
    voice = st.selectbox("Voice", list(VOICE_OPTIONS.keys()), key="voice_select")
    audio_col, _ = st.columns([1, 2])
    with audio_col:
        if st.button("Generate audio", key="make_audio"):
            try:
                with st.spinner("Creating narration..."):
                    st.session_state.audio_bytes = story_to_mp3(
                        result.title, result.story, voice=voice
                    )
                    st.session_state.audio_error = None
            except Exception as exc:
                st.session_state.audio_bytes = None
                st.session_state.audio_error = str(exc)

    if st.session_state.audio_error:
        st.error(st.session_state.audio_error)
    if st.session_state.audio_bytes:
        st.audio(st.session_state.audio_bytes, format="audio/mp3")

    try:
        pdf_bytes = story_to_pdf(
            result.title,
            result.story,
            genre=result.genre,
            tone=result.tone,
            captions=result.captions,
        )
    except Exception as exc:
        pdf_bytes = None
        st.error(f"PDF export failed: {exc}")

    txt_bytes = f"{result.title}\n\n{result.story}".encode("utf-8")
    d1, d2, d3 = st.columns(3)
    with d1:
        if pdf_bytes:
            st.download_button(
                "Download PDF",
                data=pdf_bytes,
                file_name="story.pdf",
                mime="application/pdf",
                key="dl_pdf",
            )
    with d2:
        st.download_button(
            "Download TXT",
            data=txt_bytes,
            file_name="story.txt",
            mime="text/plain",
            key="dl_txt",
        )
    with d3:
        if st.session_state.audio_bytes:
            st.download_button(
                "Download MP3",
                data=st.session_state.audio_bytes,
                file_name="story.mp3",
                mime="audio/mpeg",
                key="dl_mp3",
            )


def api_status() -> bool:
    try:
        get_api_key()
        return True
    except GeminiConfigError as exc:
        st.warning(str(exc))
        return False


def page_home() -> None:
    st.markdown('<p class="hero-kicker">AI Story Teller</p>', unsafe_allow_html=True)
    st.title("Turn imagination and images into stories")
    st.markdown(
        '<p class="muted">Write from a prompt, caption a photograph with BLIP, or weave several '
        "images into one multi-chapter narrative with Gemini.</p>",
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns(3)
    cards = [
        (c1, "Text-to-Story", "Describe an idea, pick a genre and tone, and generate a complete short story."),
        (c2, "Image-to-Story", "Upload one picture. BLIP describes the scene, then Gemini writes the tale."),
        (c3, "Multi-Image-to-Story", "Upload several images, get captions, an outline, and consistent chapters."),
    ]
    for column, title, body in cards:
        with column:
            st.markdown(
                f'<div class="option-card"><h3>{title}</h3><p class="muted">{body}</p></div>',
                unsafe_allow_html=True,
            )

    if st.session_state.current_result:
        st.divider()
        st.subheader("Latest story")
        render_result(st.session_state.current_result)


def page_text() -> None:
    st.header("Text-to-Story")
    prompt = st.text_area(
        "Story idea",
        placeholder="A young girl discovers a mysterious book in an abandoned library.",
        height=140,
    )
    genre, tone, length, style = customization_controls(include_style=True, key_prefix="text")
    if st.button("Generate story", type="primary", key="text_generate"):
        if not prompt.strip():
            st.warning("Enter a story idea first.")
        elif api_status():
            try:
                with st.spinner("Writing your story..."):
                    result = generate_from_prompt(
                        prompt, genre=genre, tone=tone, length_label=length, style=style
                    )
                save_result(result)
                st.success("Story generated.")
            except Exception as exc:
                st.error(str(exc))
    if st.session_state.current_result:
        render_result(st.session_state.current_result)


def page_image() -> None:
    st.header("Image-to-Story")
    uploaded = st.file_uploader(
        "Upload one image",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=False,
    )
    extra = st.text_input("Optional extra direction", placeholder="Make the narrator a retired sailor.")
    genre, tone, length, _ = customization_controls(key_prefix="image")

    if uploaded:
        try:
            image = image_from_upload(uploaded)
            st.image(image, caption=uploaded.name, use_container_width=True)
        except ValueError as exc:
            st.error(str(exc))
            image = None
    else:
        image = None

    if st.button("Generate story", type="primary", key="image_generate"):
        if image is None:
            st.warning("Upload a supported image to begin.")
        elif api_status():
            try:
                with st.spinner("Captioning the image and writing the story. The first BLIP load can take a minute..."):
                    result = generate_from_image(
                        image,
                        genre=genre,
                        tone=tone,
                        length_label=length,
                        extra_prompt=extra,
                    )
                save_result(result)
                st.success("Story generated from the image.")
            except Exception as exc:
                st.error(str(exc))
    if st.session_state.current_result:
        render_result(st.session_state.current_result)


def page_multi() -> None:
    st.header("Multi-Image-to-Story")
    uploaded = st.file_uploader(
        "Upload multiple images",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True,
    )
    extra = st.text_input(
        "Optional extra direction",
        placeholder="Keep a single protagonist and a hopeful ending.",
        key="multi_extra",
    )
    genre, tone, length, _ = customization_controls(key_prefix="multi")
    chapters = st.slider("Number of chapters", min_value=2, max_value=6, value=4)

    images: list[Image.Image] = []
    if uploaded:
        preview_cols = st.columns(min(4, len(uploaded)))
        for index, file in enumerate(uploaded):
            try:
                image = image_from_upload(file)
                images.append(image)
                with preview_cols[index % len(preview_cols)]:
                    st.image(image, caption=file.name, use_container_width=True)
            except ValueError as exc:
                st.error(str(exc))

    if st.button("Generate multi-chapter story", type="primary", key="multi_generate"):
        if not images:
            st.warning("Upload at least one supported image.")
        elif api_status():
            try:
                with st.spinner(
                    "Captioning every image, building an outline, then writing each chapter..."
                ):
                    result = generate_from_images(
                        images,
                        genre=genre,
                        tone=tone,
                        length_label=length,
                        chapter_count=chapters,
                        extra_prompt=extra,
                    )
                save_result(result)
                st.success(f"Generated a {chapters}-chapter story from {len(images)} image(s).")
            except Exception as exc:
                st.error(str(exc))
    if st.session_state.current_result:
        render_result(st.session_state.current_result)


def page_edit() -> None:
    st.header("Story editing")
    result = st.session_state.current_result
    if result is None:
        st.info("Generate a story first, then return here to revise it.")
        return

    original = st.session_state.original_result
    action = st.selectbox("Editing action", list(EDIT_INSTRUCTIONS.keys()))
    new_tone = st.selectbox("Target tone (for tone changes)", TONES)
    custom = st.text_area("Optional custom instructions", height=100)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Apply edit", type="primary"):
            if api_status():
                try:
                    with st.spinner("Revising the story..."):
                        updated = edit_story(
                            result, action, tone=new_tone, custom_instruction=custom
                        )
                    save_result(updated, replace_original=False)
                    st.success("Updated story is ready. The original version is kept below.")
                except Exception as exc:
                    st.error(str(exc))
    with c2:
        if st.button("Restore original"):
            if original is not None:
                save_result(original, replace_original=True)
                st.success("Original story restored.")

    st.subheader("Current version")
    if st.session_state.current_result:
        render_result(st.session_state.current_result)

    if original and st.session_state.current_result:
        if original.story != st.session_state.current_result.story:
            with st.expander("Original story"):
                st.markdown(f"**{original.title}**")
                st.write(original.story)


def page_about() -> None:
    st.header("About this project")
    st.write(
        "AI Story Teller grew out of a five-day Colab workshop: Gemini for prose, "
        "BLIP for image captions, then Streamlit for a local demo. This version keeps "
        "those goals and turns the notebook into a modular desktop app."
    )
    st.markdown(
        """
**How a story is made**

1. Text mode sends your prompt, genre, tone, length, and style to Gemini.
2. Image mode captions the photo with `Salesforce/blip-image-captioning-large`, then writes from that caption.
3. Multi-image mode captions every file, builds a chapter outline, then writes the number of chapters you asked for, passing prior chapters so names and tense stay consistent.

Stories can be revised, read aloud with gTTS, and exported as PDF or TXT.
        """
    )
    st.markdown(
        "**Security:** API keys belong in `.env`, never in source. Keys that appeared in the original Colab/Streamlit snippet should be rotated in Google AI Studio and ngrok."
    )


def main() -> None:
    st.set_page_config(
        page_title="AI Story Teller",
        page_icon="📖",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    load_css()
    init_state()

    with st.sidebar:
        st.markdown("### AI STORY TELLER")
        st.caption("Turn your imagination and images into beautiful stories with AI.")
        page = st.radio("Navigate", PAGES, index=PAGES.index(st.session_state.page))
        st.session_state.page = page
        st.divider()
        if api_status():
            st.success("Gemini API key loaded.")
        st.caption("BLIP loads on first image story and may take a minute.")

    pages = {
        "Home": page_home,
        "Text-to-Story": page_text,
        "Image-to-Story": page_image,
        "Multi-Image-to-Story": page_multi,
        "Story Editing": page_edit,
        "About Project": page_about,
    }
    pages[page]()


if __name__ == "__main__":
    main()
