from __future__ import annotations

_KEYWORDS: dict[str, list[str]] = {
    "excellent": ["как новый", "идеал", "без дефектов", "новое"],
    "good": ["хорошее состояние", "рабочее состояние", "мелкие царапины"],
    "fair": ["удовлетворительное", "потёртост", "царапины", "скол"],
    "parts": ["на запчасти", "не включается", "разбит", "не подлежит ремонту"],
}


def classify_condition(condition_text: str | None) -> str | None:
    """Maps free-text condition (from a provider that has no structured
    condition field) onto the four-tier ConditionKey enum the frontend
    filters/badges use: excellent | good | fair | parts.
    """
    if not condition_text:
        return None

    lowered = condition_text.lower()
    for key, keywords in _KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            return key
    return None
