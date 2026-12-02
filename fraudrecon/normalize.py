"""Normalisation helpers.

Every comparison starts by putting both values into the same shape, so that
formatting differences (case, punctuation, date style, country codes) are not
mistaken for real discrepancies.
"""

from __future__ import annotations

import math
import re
import unicodedata
from datetime import date, datetime

TITLES = {"mr", "mrs", "ms", "miss", "dr", "prof", "sir", "chief", "alhaji", "alhaja"}

ADDRESS_ABBREVIATIONS = {
    "st": "street",
    "rd": "road",
    "ave": "avenue",
    "av": "avenue",
    "cres": "crescent",
    "cl": "close",
    "ln": "lane",
    "dr": "drive",
    "apt": "flat",
    "apartment": "flat",
    "no": "",
    "plot": "",
}

# Day-first formats are tried before month-first ones (UK and Nigerian style).
DATE_FORMATS_DAY_FIRST = [
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d.%m.%Y",
    "%d %b %Y",
    "%d %B %Y",
    "%Y/%m/%d",
    "%m/%d/%Y",
]


def strip_accents(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def text(value: str | None) -> str:
    """Lower-case, remove accents and punctuation, collapse whitespace."""
    if value is None:
        return ""
    cleaned = strip_accents(str(value)).lower()
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def name_tokens(value: str | None) -> list[str]:
    """Name as sorted tokens with titles removed, so word order does not matter."""
    tokens = [t for t in text(value).split() if t not in TITLES]
    return sorted(tokens)


def name(value: str | None) -> str:
    return " ".join(name_tokens(value))


def address(value: str | None) -> str:
    tokens = []
    for token in text(value).split():
        replacement = ADDRESS_ABBREVIATIONS.get(token, token)
        if replacement:
            tokens.append(replacement)
    return " ".join(tokens)


def phone(value: str | None, keep_digits: int = 10) -> str:
    """Digits only, keeping the last `keep_digits` so +234 / +44 / leading 0 compare equal."""
    digits = re.sub(r"\D", "", str(value or ""))
    return digits[-keep_digits:] if digits else ""


def identifier(value: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(value or "").upper())


def amount(value: str | None) -> float | None:
    if value is None:
        return None
    cleaned = re.sub(r"[^0-9.\-]", "", str(value))
    if cleaned in {"", ".", "-"}:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_date(value: str | None) -> date | None:
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    for fmt in DATE_FORMATS_DAY_FIRST:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def is_blank(value: str | None) -> bool:
    return value is None or str(value).strip() == ""


def coordinates(value: str | None) -> tuple[float, float] | None:
    """'6.6018, 3.3515' -> (6.6018, 3.3515); None if unreadable or out of range."""
    parts = re.findall(r"-?\d+(?:\.\d+)?", str(value or ""))
    if len(parts) != 2:
        return None
    lat, lon = float(parts[0]), float(parts[1])
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def distance_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Great-circle distance (haversine)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(h))
