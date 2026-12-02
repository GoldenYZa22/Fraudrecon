"""Field comparators.

Each comparator takes a declared value (what the applicant or a field visit
said) and a reference value (what the system of record holds) and returns a
Finding with a status and a plain-English reason. Reasons matter as much as
statuses: an investigator has to be able to explain every flag.
"""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher

from . import names
from . import normalize as n

MATCH = "match"
MINOR = "minor"  # probably formatting, a typo or an omission
MISMATCH = "mismatch"
MISSING_DECLARED = "missing_declared"
MISSING_REFERENCE = "missing_reference"


@dataclass
class Finding:
    field: str
    role: str
    status: str
    score: float
    declared: str
    reference: str
    reason: str

    def to_dict(self) -> dict:
        return {
            "field": self.field,
            "role": self.role,
            "status": self.status,
            "score": round(self.score, 3),
            "declared": self.declared,
            "reference": self.reference,
            "reason": self.reason,
        }


def similarity(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def edit_distance(a: str, b: str) -> int:
    """Levenshtein distance; inputs here are short, so O(len(a)*len(b)) is fine."""
    if a == b:
        return 0
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + (ca != cb),
            ))
        previous = current
    return previous[-1]


def _status_from_score(score: float, match_at: float, minor_at: float) -> str:
    if score >= match_at:
        return MATCH
    if score >= minor_at:
        return MINOR
    return MISMATCH


def compare_name(declared: str, reference: str) -> tuple[str, float, str]:
    d_tokens, r_tokens = n.name_tokens(declared), n.name_tokens(reference)
    d, r = " ".join(d_tokens), " ".join(r_tokens)
    if d == r:
        return MATCH, 1.0, "Names match (ignoring case, titles and word order)."

    pairs, left, right = names.align(d_tokens, r_tokens)
    variants = [f"{a}/{b}" for a, b, rel in pairs if rel == "variant"]
    shorts = [f"{a}/{b}" for a, b, rel in pairs if rel == "short"]
    if pairs and not left and not right:
        if shorts:
            return MINOR, 0.9, f"Names match if {', '.join(shorts)} is a short form of the same name."
        return MATCH, 1.0, f"Names match allowing for known spelling variants ({', '.join(variants)})."
    if pairs and (not left or not right):
        extra = ", ".join(left or right)
        note = f" Allowing for {', '.join(variants + shorts)}." if variants or shorts else ""
        return MINOR, 0.9, f"One name has an extra part ({extra}), e.g. a middle name left out.{note}"

    score = similarity(d, r)
    status = _status_from_score(score, 0.95, 0.8)
    if status == MINOR:
        return status, score, f"Names are close ({score:.0%} similar): possible spelling variant or typo."
    if status == MATCH:
        return status, score, "Names match apart from trivial differences."
    return status, score, f"Names differ ({score:.0%} similar)."


def compare_date(declared: str, reference: str) -> tuple[str, float, str]:
    d, r = n.parse_date(declared), n.parse_date(reference)
    if d is None or r is None:
        which = "declared" if d is None else "reference"
        return MISMATCH, 0.0, f"Could not read the {which} date."
    if d == r:
        return MATCH, 1.0, "Dates match."
    if d.year == r.year and d.day == r.month and d.month == r.day:
        return MINOR, 0.8, "Day and month are transposed: likely a date-format error."
    gap = abs((d - r).days)
    years = gap / 365.25
    if years >= 1:
        return MISMATCH, 0.0, f"Dates differ by about {years:.1f} years."
    return MISMATCH, 0.0, f"Dates differ by {gap} days."


def compare_phone(declared: str, reference: str) -> tuple[str, float, str]:
    d, r = n.phone(declared), n.phone(reference)
    if d == r:
        return MATCH, 1.0, "Phone numbers match (ignoring country code and formatting)."
    if edit_distance(d, r) == 1:
        return MINOR, 0.9, "Phone numbers differ by one digit: possible typo."
    return MISMATCH, 0.0, "Phone numbers differ."


def compare_identifier(declared: str, reference: str) -> tuple[str, float, str]:
    d, r = n.identifier(declared), n.identifier(reference)
    if d == r:
        return MATCH, 1.0, "Identifiers match."
    distance = edit_distance(d, r)
    if distance == 1:
        return MINOR, 0.9, "Identifiers differ by one character: possible typo."
    if sorted(d) == sorted(r):
        return MINOR, 0.8, "Identifiers contain the same characters in a different order: possible transposition."
    return MISMATCH, 0.0, f"Identifiers differ ({distance} characters changed)."


def compare_address(declared: str, reference: str) -> tuple[str, float, str]:
    d, r = n.address(declared), n.address(reference)
    if d == r:
        return MATCH, 1.0, "Addresses match (ignoring abbreviations and punctuation)."
    score = max(similarity(d, r), similarity(" ".join(sorted(d.split())), " ".join(sorted(r.split()))))
    status = _status_from_score(score, 0.92, 0.75)
    if status == MINOR:
        return status, score, f"Addresses are similar ({score:.0%}): possible formatting difference."
    if status == MATCH:
        return status, score, "Addresses match apart from trivial differences."
    return status, score, f"Addresses differ ({score:.0%} similar)."


def compare_amount(declared: str, reference: str, tolerance: float = 0.01) -> tuple[str, float, str]:
    d, r = n.amount(declared), n.amount(reference)
    if d is None or r is None:
        which = "declared" if d is None else "reference"
        return MISMATCH, 0.0, f"Could not read the {which} amount."
    if r == 0:
        return (MATCH, 1.0, "Amounts match.") if d == 0 else (MISMATCH, 0.0, "Reference amount is zero but a non-zero amount was declared.")
    diff = (d - r) / abs(r)
    direction = "higher" if diff > 0 else "lower"
    if abs(diff) <= tolerance:
        return MATCH, 1.0, "Amounts match within tolerance."
    if abs(diff) <= 0.10:
        return MINOR, 0.8, f"Declared amount is {abs(diff):.0%} {direction} than the record."
    return MISMATCH, 0.0, f"Declared amount is {abs(diff):.0%} {direction} than the record."


def compare_location(declared: str, reference: str, tolerance_km: float = 0.5) -> tuple[str, float, str]:
    d, r = n.coordinates(declared), n.coordinates(reference)
    if d is None or r is None:
        which = "declared" if d is None else "reference"
        return MISMATCH, 0.0, f"Could not read the {which} coordinates (expected 'latitude, longitude')."
    km = n.distance_km(d, r)
    if km <= tolerance_km:
        return MATCH, 1.0, f"Locations agree (within {km * 1000:.0f} m)."
    if km <= tolerance_km * 4:
        return MINOR, 0.8, f"Locations are {km:.1f} km apart: possibly a nearby landmark or GPS drift."
    return MISMATCH, 0.0, f"Locations are {km:.1f} km apart."


def compare_text(declared: str, reference: str) -> tuple[str, float, str]:
    d, r = n.text(declared), n.text(reference)
    if d == r:
        return MATCH, 1.0, "Values match."
    score = similarity(d, r)
    status = _status_from_score(score, 0.95, 0.8)
    return status, score, f"Values {'are similar' if status == MINOR else 'differ'} ({score:.0%} similar)."


COMPARATORS = {
    "name": compare_name,
    "date": compare_date,
    "phone": compare_phone,
    "id": compare_identifier,
    "address": compare_address,
    "amount": compare_amount,
    "location": compare_location,
    "text": compare_text,
}


def compare_field(
    field: str,
    ftype: str,
    role: str,
    declared: str | None,
    reference: str | None,
    tolerance: float | None = None,
) -> Finding:
    if ftype not in COMPARATORS:
        raise ValueError(f"Unknown field type '{ftype}' for '{field}'. Use one of: {', '.join(COMPARATORS)}")
    d = "" if declared is None else str(declared).strip()
    r = "" if reference is None else str(reference).strip()
    if n.is_blank(d) and n.is_blank(r):
        return Finding(field, role, MATCH, 1.0, d, r, "Both values are empty.")
    if n.is_blank(d):
        return Finding(field, role, MISSING_DECLARED, 0.0, d, r, "Value was not declared.")
    if n.is_blank(r):
        return Finding(field, role, MISSING_REFERENCE, 0.0, d, r, "No value in the reference record.")
    if ftype == "amount" and tolerance is not None:
        status, score, reason = compare_amount(d, r, tolerance)
    elif ftype == "location" and tolerance is not None:
        status, score, reason = compare_location(d, r, tolerance)
    else:
        status, score, reason = COMPARATORS[ftype](d, r)
    return Finding(field, role, status, score, d, r, reason)
