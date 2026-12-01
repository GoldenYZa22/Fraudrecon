"""Cross-case linking.

Fraud rings reuse things: one phone number, one device, one address behind
several "different" applicants. Looking at each case alone misses this, so the
linker indexes linkable fields across all declared records and flags values
shared by people with different names.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from . import normalize as n
from .compare import similarity

NORMALISERS = {
    "phone": n.phone,
    "id": n.identifier,
    "address": n.address,
    "text": n.text,
    "name": n.name,
    "date": lambda v: str(n.parse_date(v) or ""),
    "amount": lambda v: str(n.amount(v) or ""),
}

LINK_WEIGHT = 30


@dataclass
class Link:
    field: str
    value: str
    cases: list[str]
    names: list[str]

    def describe(self, for_case: str) -> str:
        others = [c for c in self.cases if c != for_case]
        return (
            f"The same {self.field} is declared by {len(self.cases)} applicants with different names "
            f"(also in case{'s' if len(others) > 1 else ''} {', '.join(others)})."
        )

    def to_dict(self) -> dict:
        return {"field": self.field, "value": self.value, "cases": self.cases, "names": self.names}


def _distinct_people(names: list[str], threshold: float = 0.8) -> int:
    """Count name clusters, treating close spellings as the same person."""
    clusters: list[str] = []
    for name in names:
        if not any(similarity(name, existing) >= threshold for existing in clusters):
            clusters.append(name)
    return len(clusters)


def find_links(
    records: dict[str, dict[str, str]],
    fields: list[dict],
    name_column: str | None,
) -> list[Link]:
    links: list[Link] = []
    for spec in fields:
        if not spec.get("link"):
            continue
        column, ftype = spec["column"], spec["type"]
        normalise = NORMALISERS.get(ftype, n.text)
        index: dict[str, list[str]] = defaultdict(list)
        for case_id, record in records.items():
            value = record.get(column)
            if n.is_blank(value):
                continue
            key = normalise(value)
            if key:
                index[key].append(case_id)
        for value, cases in index.items():
            if len(cases) < 2:
                continue
            names = [n.name(records[c].get(name_column, "")) for c in cases] if name_column else []
            if name_column and _distinct_people(names) < 2:
                continue
            links.append(Link(column, value, sorted(cases), names))
    return links
