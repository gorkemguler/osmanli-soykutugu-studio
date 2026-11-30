"""Automated Privacy / PII Guard — ensures ZERO real family data or watermarked BOA scans enter Git."""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "dist", "build"}
TEXT_EXTS = {".py", ".md", ".json", ".js", ".html", ".css", ".yml", ".yaml", ".toml", ".txt", ".csv"}

# Patterns that must NEVER appear in the public open-source repository
FORBIDDEN_PATTERNS = [
    re.compile(r"tarafından\s+\d{2}\.\d{2}\.\d{4}.*görüntülenmiştir", re.IGNORECASE),
    re.compile(r"Kadriye\s+Gökmen", re.IGNORECASE),
    re.compile(r"Murathan\s+Akkılıç", re.IGNORECASE),
    re.compile(r"Erhan\s+Akkılıç", re.IGNORECASE),
    re.compile(r"Ali\s+Güler", re.IGNORECASE),
    re.compile(r"Hüseyin\s+Güler", re.IGNORECASE),
    re.compile(r"\b[1-9]\d{10}\b"),  # 11-digit Turkish T.C. Kimlik No format
]


def test_no_pii_or_watermarked_boa_data_in_repo():
    violations = []
    for path in REPO_ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in TEXT_EXTS:
            continue
        if path.name == "test_privacy_guard.py":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pat in FORBIDDEN_PATTERNS:
            m = pat.search(text)
            if m:
                violations.append(f"{path.relative_to(REPO_ROOT)}: matched '{m.group(0)}'")
    assert not violations, "Privacy/PII Guard failed:\n" + "\n".join(violations)
