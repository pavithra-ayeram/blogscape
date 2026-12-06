import math
import re

_FENCE = re.compile(r"```.*?```", re.S)
_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_HEADING = re.compile(r"^#{1,6}\s*(.+?)\s*$", re.M)
_LIST_MARKER = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+", re.M)
_MD_CHARS = re.compile(r"[#*_`>~]")
_SPACE = re.compile(r"\s+")


def make_excerpt(markdown_text, limit=160):
    """Plain-text excerpt cut at a word boundary (never mid-word)."""
    text = _FENCE.sub(" ", markdown_text or "")
    text = _LINK.sub(r"\1", text)
    text = _HEADING.sub(lambda m: m.group(1).rstrip(".:!?") + ".", text)
    text = _LIST_MARKER.sub("", text)
    text = _MD_CHARS.sub("", text)
    text = _SPACE.sub(" ", text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(".,;:!?-")
    return cut + "\u2026"


def reading_time_minutes(text, words_per_minute=200):
    words = len((text or "").split())
    return max(1, math.ceil(words / words_per_minute))


def escape_like(value):
    """Escape LIKE wildcards so user search text is matched literally."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
