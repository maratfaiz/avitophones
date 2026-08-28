from __future__ import annotations


def extract_text_from_images(image_urls: list[str]) -> str | None:
    """Stub for OCR over screenshot images (e.g. Settings > IMEI, or iCloud
    status screens) using Tesseract or a cloud OCR API.

    Wiring this up requires downloading each image and running OCR, which is
    out of scope for the MVP; it returns None so downstream checks correctly
    treat the result as "not checked" instead of failing or guessing.
    """
    return None
