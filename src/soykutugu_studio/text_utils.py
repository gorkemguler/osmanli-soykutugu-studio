"""Turkish-aware string casing helpers (avoids Python's İ -> i + combining dot bug)."""

from __future__ import annotations


def tr_lower(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower()


def tr_upper(text: str) -> str:
    return text.replace("i", "İ").replace("ı", "I").upper()


def tr_title(text: str) -> str:
    words = []
    for raw in str(text or "").split():
        low = tr_lower(raw)
        if not low:
            continue
        first = tr_upper(low[0])
        words.append(first + low[1:])
    return " ".join(words)
