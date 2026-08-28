from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ImageAnalysisResult:
    risks: list[str] = field(default_factory=list)
    status: str = "not_implemented"
    notes: str | None = None


class ImageAnalyzer(Protocol):
    """Extension point for real computer-vision analysis (cracked screen,
    water-damage indicators, camera/logo authenticity) via an external ML
    API. Same shape as TextAnalyzer so a caller can treat both uniformly."""

    def analyze(self, image_urls: list[str]) -> ImageAnalysisResult: ...


class PlaceholderImageAnalyzer:
    """Stub: no ML/vision integration wired up yet. Returns an explicit
    "not analyzed" result instead of guessing, so callers can distinguish
    "checked, looks fine" from "never checked".

    TODO: анализ изображений (треснутый экран, вода, оригинальность
    камеры/логотипа) через внешний ML API/сервис компьютерного зрения.
    """

    def analyze(self, image_urls: list[str]) -> ImageAnalysisResult:
        if not image_urls:
            return ImageAnalysisResult(status="no_images")
        return ImageAnalysisResult(
            status="not_implemented",
            notes=f"{len(image_urls)} image(s) queued for analysis - no vision provider configured yet",
        )


def get_image_analyzer() -> ImageAnalyzer:
    return PlaceholderImageAnalyzer()
