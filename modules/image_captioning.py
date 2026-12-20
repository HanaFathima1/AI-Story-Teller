"""BLIP image captioning for single and multi-image story modes."""

from __future__ import annotations

from typing import Iterable

from PIL import Image

BLIP_MODEL_ID = "Salesforce/blip-image-captioning-large"

_processor = None
_model = None
_device = "cpu"


def _ensure_model():
    global _processor, _model, _device
    if _processor is not None and _model is not None:
        return

    try:
        import torch
        from transformers import BlipForConditionalGeneration, BlipProcessor
    except ImportError as exc:
        raise RuntimeError(
            "Image captioning requires transformers, torch, and Pillow. "
            "Install dependencies from requirements.txt."
        ) from exc

    _device = "cuda" if torch.cuda.is_available() else "cpu"
    try:
        _processor = BlipProcessor.from_pretrained(BLIP_MODEL_ID)
        _model = BlipForConditionalGeneration.from_pretrained(BLIP_MODEL_ID)
        _model.to(_device)
        _model.eval()
    except Exception as exc:
        raise RuntimeError(
            f"Failed to load BLIP model '{BLIP_MODEL_ID}': {exc}"
        ) from exc


def _to_rgb(image: Image.Image) -> Image.Image:
    if image.mode != "RGB":
        return image.convert("RGB")
    return image


def caption_image(image: Image.Image, max_new_tokens: int = 40) -> str:
    """Generate a caption for one PIL image."""
    _ensure_model()
    import torch

    rgb = _to_rgb(image)
    inputs = _processor(images=rgb, return_tensors="pt")
    inputs = {key: value.to(_device) for key, value in inputs.items()}

    with torch.no_grad():
        output_ids = _model.generate(**inputs, max_new_tokens=max_new_tokens)

    caption = _processor.decode(output_ids[0], skip_special_tokens=True)
    caption = caption.strip()
    if not caption:
        raise RuntimeError("BLIP produced an empty caption for an uploaded image.")
    return caption


def caption_images(images: Iterable[Image.Image], max_new_tokens: int = 40) -> list[str]:
    """Caption every uploaded image, not only the last one."""
    image_list = list(images)
    if not image_list:
        raise ValueError("No images were provided for captioning.")
    return [caption_image(image, max_new_tokens=max_new_tokens) for image in image_list]
