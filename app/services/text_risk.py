from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

# Ordered (pattern, risk label) - first match per group wins so more
# specific phrases can be listed before generic ones.
_RISK_PATTERNS: list[tuple[str, str]] = [
    ("после воды", "risk:WaterDamage"),
    ("топили", "risk:WaterDamage"),
    ("замена экрана", "risk:ScreenReplaced"),
    ("экран меняли", "risk:ScreenReplaced"),
    ("неоригинальный экран", "risk:ScreenReplaced"),
    ("нет коробки", "risk:NoBox"),
    ("без коробки", "risk:NoBox"),
    ("icloud активирован", "risk:ActivationLock"),
    ("в блоке", "risk:ActivationLock"),
    ("трещин", "risk:Cracked"),
    ("скол", "risk:Cracked"),
    ("разбит", "risk:Cracked"),
    ("не включается", "risk:NotWorking"),
    ("не подлежит ремонту", "risk:NotWorking"),
]

_REASON_PATTERNS: list[tuple[str, str]] = [
    ("переезжаю", "reason:Relocating"),
    ("переезд", "reason:Relocating"),
    ("срочно", "reason:QuickSale"),
    ("срочная продажа", "reason:QuickSale"),
    ("купил новый", "reason:UpgradedPhone"),
    ("другой телефон нужен", "reason:UpgradedPhone"),
    ("деньги нужны", "reason:NeedsMoney"),
]

_REASON_LABELS = {
    "reason:Relocating": "Низкая цена, т.к. продавец срочно уезжает",
    "reason:QuickSale": "Продавец торопится продать",
    "reason:UpgradedPhone": "Продавец купил новый телефон",
    "reason:NeedsMoney": "Продавцу срочно нужны деньги",
}


@dataclass
class TextAnalysisResult:
    risks: list[str] = field(default_factory=list)
    reason: str | None = None
    reason_label: str | None = None


class TextAnalyzer(Protocol):
    """Extension point: swap KeywordTextAnalyzer for an ML-based classifier
    without changing any caller."""

    def analyze(self, text: str | None) -> TextAnalysisResult: ...


class KeywordTextAnalyzer:
    """Rule-based text analyzer: regex/keyword matching over the listing
    title+description, flagging risk phrases and a likely reason for a
    below-market price. Placeholder for a future ML model behind the same
    TextAnalyzer interface."""

    def analyze(self, text: str | None) -> TextAnalysisResult:
        if not text:
            return TextAnalysisResult()

        lowered = text.lower()
        risks = [label for phrase, label in _RISK_PATTERNS if phrase in lowered]
        # de-duplicate while preserving order
        risks = list(dict.fromkeys(risks))

        reason = None
        reason_label = None
        for phrase, label in _REASON_PATTERNS:
            if phrase in lowered:
                reason = label
                reason_label = _REASON_LABELS[label]
                break

        return TextAnalysisResult(risks=risks, reason=reason, reason_label=reason_label)


def get_text_analyzer() -> TextAnalyzer:
    return KeywordTextAnalyzer()
