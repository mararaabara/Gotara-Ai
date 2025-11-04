# scripts/lang_gate.py
import re
import langid # type: ignore

# Precompile
ETHIOPIC_BLOCK = re.compile(r"[\u1200-\u137F]")
LATIN_BLOCK = re.compile(r"[A-Za-z]")

# Oromo hints: common digraphs and vocabulary fragments
OROMO_HINTS = re.compile(
    r"\b(afaan\s*oromoo|oromoo|dubbii|ijoo|wal|dh|sh|ch|qubee|oromiyya)\b",
    re.IGNORECASE
)

def has_ethiopic(text: str) -> bool:
    return bool(ETHIOPIC_BLOCK.search(text))

def looks_latin(text: str) -> bool:
    return bool(LATIN_BLOCK.search(text))

def is_oromo_by_heuristics(text: str) -> bool:
    if not looks_latin(text):
        return False
    # Oromo often uses 'dh', 'sh', 'ch' and specific words
    return bool(OROMO_HINTS.search(text))

def detect_language(text: str) -> str:
    """
    Returns 'amharic', 'oromo', or 'other'.
    """
    t = (text or "").strip()
    if not t:
        return "other"

    # 1) Strong script check for Amharic
    if has_ethiopic(t):
        return "amharic"

    # 2) Oromo heuristics on Latin text
    if is_oromo_by_heuristics(t):
        return "oromo"

    # 3) Fallback to langid for edge cases
    code, _ = langid.classify(t)
    if code in ("am", "amh"):
        return "amharic"
    if code in ("om", "orm"):
        return "oromo"

    return "other"