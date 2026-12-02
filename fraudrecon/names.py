"""Transliteration-aware name matching.

Many names have several accepted spellings (Muhammad / Mohammed / Mamman,
Aisha / Aishat / Ayisha) or common short forms (Oluwaseun / Oluseun / Seun,
Chukwuemeka / Emeka, Babatunde / Tunde). Treating these as different people
wrongly flags honest applicants; treating any similar-looking name as the same
person misses fraud. This module recognises known variants and short forms
explicitly, so each decision can be explained.

The lists below are a starting point, focused on names common in Nigeria
(Yoruba, Igbo, Hausa and Arabic-origin names). Extend them with care: every
entry makes the matcher more forgiving.
"""

from __future__ import annotations

import re

# Groups of spellings treated as the same name. The first entry is canonical.
VARIANT_GROUPS: list[list[str]] = [
    ["muhammad", "mohammed", "mohammad", "muhammed", "mohamed", "mohamad", "muhamed", "mamman"],
    ["ahmad", "ahmed", "ahmadu", "amadu"],
    ["ibrahim", "ibraheem", "ibrahima"],
    ["yusuf", "yusuff", "yussuf", "yusufu"],
    ["aisha", "aishat", "aishatu", "ayisha", "aishah"],
    ["fatima", "fatimah", "fatimat", "fatimatu"],
    ["khadija", "khadijat", "khadijah", "kadija"],
    ["hauwa", "hawwa", "hawa"],
    ["abdullahi", "abdullah", "abdulahi"],
    ["suleiman", "sulaiman", "sulayman", "suleman"],
    ["usman", "uthman", "usmanu", "osman"],
    ["idris", "idrisu"],
    ["abubakar", "abubakr", "abubakari"],
    ["rukayat", "rukayya", "rukayyah", "rukkaya"],
    ["mariam", "maryam", "mariyam", "mariamu"],
    ["zainab", "zaynab", "zainabu"],
    ["halima", "halimat", "halimah"],
    ["kehinde", "kehindey"],
]

# Prefixes commonly dropped to form a short name: Oluwaseun -> Seun,
# Chukwuemeka -> Emeka, Babatunde -> Tunde, Abdulrahman -> Rahman.
SHORT_FORM_PREFIXES = [
    "oluwa", "olu", "ade", "baba", "ayo", "oyin", "olo",  # Yoruba
    "chukwu", "chi", "nna",                                 # Igbo
    "abdul",                                                # Arabic / Hausa
]

_CANONICAL = {spelling: group[0] for group in VARIANT_GROUPS for spelling in group}


def phonetic_key(token: str) -> str:
    """Reduce spelling noise: ph->f, oo/ou->u, ee->i, final 'h' after a vowel, doubled letters."""
    t = token.lower()
    t = t.replace("ph", "f").replace("kh", "k")
    t = t.replace("oo", "u").replace("ou", "u").replace("ee", "i")
    t = re.sub(r"(?<=[aeiou])h$", "", t)
    t = re.sub(r"(.)\1+", r"\1", t)
    return t


def canonical(token: str) -> str:
    """Known variant group if any, else the phonetic key."""
    return _CANONICAL.get(token, phonetic_key(token))


# Prefixes that are spellings of each other (Oluwaseun / Oluseun).
EQUIVALENT_PREFIXES = [{"oluwa", "olu"}]


def split_prefix(token: str) -> tuple[str, str] | None:
    """(prefix, rest) if the token starts with a known prefix and leaves a plausible name."""
    for prefix in sorted(SHORT_FORM_PREFIXES, key=len, reverse=True):
        if token.startswith(prefix) and len(token) - len(prefix) >= 3:
            return prefix, token[len(prefix):]
    return None


def root(token: str) -> str | None:
    """The name left after removing a known prefix."""
    split = split_prefix(token)
    return split[1] if split else None


def _same_prefix(p: str, q: str) -> bool:
    return p == q or any(p in group and q in group for group in EQUIVALENT_PREFIXES)


def relation(a: str, b: str) -> str | None:
    """How two name tokens relate: 'same', 'variant', 'short' or None."""
    if a == b:
        return "same"
    if canonical(a) == canonical(b):
        return "variant"
    ra, rb = root(a), root(b)
    if (ra and canonical(ra) == canonical(b)) or (rb and canonical(rb) == canonical(a)):
        return "short"
    sa, sb = split_prefix(a), split_prefix(b)
    if sa and sb and _same_prefix(sa[0], sb[0]) and canonical(sa[1]) == canonical(sb[1]):
        return "variant"  # Oluwaseun / Oluseun: the same name, spelled two ways
    return None


def align(declared: list[str], reference: list[str]) -> tuple[list[tuple[str, str, str]], list[str], list[str]]:
    """Pair tokens one-to-one, preferring exact, then variant, then short-form matches.

    Returns (pairs, unmatched_declared, unmatched_reference); each pair is
    (declared_token, reference_token, relation).
    """
    left, right = list(declared), list(reference)
    pairs = []
    for wanted in ("same", "variant", "short"):
        for d in list(left):
            for r in right:
                if relation(d, r) == wanted:
                    pairs.append((d, r, wanted))
                    left.remove(d)
                    right.remove(r)
                    break
    return pairs, left, right
