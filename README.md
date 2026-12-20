# AI Story Teller

Turn a text prompt or one or more images into a titled story, then edit, listen, and export.

This project started as a Google Colab notebook (Gemini + BLIP + Streamlit). The notebook logic is preserved, but the code is split into modules, errors from the Colab/Streamlit demo are fixed, and the app runs locally without ngrok.

## Features

- **Text-to-Story:** prompt plus genre, tone, length, and writing style
- **Image-to-Story:** BLIP caption → Gemini story
- **Multi-Image-to-Story:** caption every image, outline, then N coherent chapters
- **Editing:** tone change, expand, shorten, grammar, new ending, more detail, alternate version
- **Exports:** PDF, TXT, and MP3 (gTTS), with in-app audio playback

## Project layout

```
AI_Story_Teller/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── modules/
│   ├── gemini_service.py
│   ├── image_captioning.py
│   ├── story_generator.py
│   ├── story_editor.py
│   ├── audio_generator.py
│   └── pdf_generator.py
├── assets/
│   └── styles.css
└── outputs/
```

## Setup

1. Create a virtual environment and install dependencies:

```bash
cd /path/to/ai_storyteller
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The first image-story run downloads `Salesforce/blip-image-captioning-large` (PyTorch + transformers). That can take several minutes and needs disk space.

2. Add a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey):

```bash
cp .env.example .env
```

Edit `.env`:

```
GEMINI_API_KEY=your_api_key_here
```

Never commit `.env` or paste keys into Python files.

3. Launch the app:

```bash
streamlit run app.py
```

Open the local URL Streamlit prints (usually `http://localhost:8501`). ngrok is not required.

## Using the app

1. Choose **Text-to-Story**, **Image-to-Story**, or **Multi-Image-to-Story** in the sidebar.
2. Set genre, tone, and length. For text mode, also pick a writing style. For multi-image mode, pick how many chapters (2–6).
3. Click generate. Captions (if any) and the story stay in session state so widgets do not wipe the result.
4. Open **Story Editing** to revise without losing the original.
5. Generate audio, then download PDF, TXT, or MP3.

Supported uploads: JPG, JPEG, PNG, WebP.

## Security — rotate leaked keys

The original notebook/Streamlit snippet contained a live **Gemini API key** and an **ngrok auth token**. Treat those as compromised:

1. Create a new Gemini key in Google AI Studio and delete the old one.
2. Rotate the ngrok token in the ngrok dashboard.
3. Put only the new Gemini key in `.env`.

This repository does not store those credentials.

## Errors found in the original code

| Issue | What was wrong | Fix |
| --- | --- | --- |
| Mixed Gemini SDKs | Day 1 used `google.genai.Client`; the Streamlit cell used `google.generativeai` | One client: `google-genai` (`from google import genai`) |
| Hardcoded secrets | Gemini and ngrok tokens in source | `python-dotenv` + `.env`; ngrok removed from the local app |
| Client created too early | `genai.Client()` ran before the API key check | Key is required before any request; UI shows a clear warning |
| Last image only (Day 2) | Caption loop overwrote `image`; only the last file was captioned | Every upload is converted and captioned |
| `skip_special_tokkens` | Typo in BLIP decode | `skip_special_tokens=True` |
| Chapter count | Outline asked for 4 chapters; `range(1, 4)` wrote 3 | Loop uses the user-selected chapter count |
| Caption print nested in loop | Day 3 printed the growing list on every image | Captions collected, then shown in the UI |
| PDF overflow | ReportLab wrote one page without wrapping/pagination | Wrapped lines and new pages when `y` hits the bottom margin |
| Empty PDF/audio handlers | Broad `except` / Colab-only download | Explicit errors in the UI; Streamlit download buttons |
| Colab-only APIs | `google.colab.files`, `display()`, ipywidgets | Streamlit uploaders, previews, and session state |
| `%%writefile` commented out | Streamlit was launched against a missing file | `app.py` is the real entry point |
| `ngrok.kill()` | Called without a working local app flow | Local Streamlit only |

## What was tested without a live API key

- Python syntax of every module (`python -m py_compile`)
- Import of PDF generation and title parsing without network
- Streamlit app boot (UI, navigation, empty-input warnings)

Live Gemini generation, BLIP captioning, gTTS, and file downloads need a valid `GEMINI_API_KEY` and a first-time model download. If those fail, the app surfaces the exception instead of swallowing it.
