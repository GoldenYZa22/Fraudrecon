"""Inference rules.

Each rule is a small, explicit argument: if these premises hold, then this
conclusion follows. The tool never says "fraud". It says which pattern the
evidence fits and why, so a human investigator can test the conclusion.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .compare import MATCH, MINOR, MISMATCH, MISSING_DECLARED, Finding

FindingsByRole = dict[str, Finding]


@dataclass
class Inference:
    rule_id: str
    title: str
    premises: list[str]
    conclusion: str
    weight: int

    def explain(self) -> str:
        return f"Because {'; and '.join(self.premises)}, {self.conclusion}"

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "premises": self.premises,
            "conclusion": self.conclusion,
            "weight": self.weight,
            "explanation": self.explain(),
        }


@dataclass
class Rule:
    rule_id: str
    title: str
    weight: int
    applies: Callable[[FindingsByRole], list[str] | None]
    conclusion: str
    roles_needed: tuple[str, ...] = field(default_factory=tuple)

    def evaluate(self, findings: FindingsByRole) -> Inference | None:
        if any(role not in findings for role in self.roles_needed):
            return None
        premises = self.applies(findings)
        if not premises:
            return None
        return Inference(self.rule_id, self.title, premises, self.conclusion, self.weight)


def _is(findings: FindingsByRole, role: str, *statuses: str) -> bool:
    return role in findings and findings[role].status in statuses


def _identity_substitution(f: FindingsByRole) -> list[str] | None:
    if not _is(f, "name", MISMATCH):
        return None
    anchors = [r for r in ("id", "dob") if _is(f, r, MATCH)]
    if not anchors:
        return None
    return ["the declared name does not match the record"] + [
        f"the {'identifier' if r == 'id' else 'date of birth'} does match" for r in anchors
    ]


def _synthetic_identity(f: FindingsByRole) -> list[str] | None:
    if _is(f, "name", MATCH, MINOR) and _is(f, "dob", MISMATCH) and _is(f, "id", MISMATCH):
        return [
            "the name matches the record",
            "the date of birth does not",
            "the identifier does not",
        ]
    return None


def _contact_change(f: FindingsByRole) -> list[str] | None:
    identity_ok = _is(f, "name", MATCH, MINOR) and (_is(f, "id", MATCH) or _is(f, "dob", MATCH))
    if not identity_ok:
        return None
    changed = [r for r in ("phone", "address") if _is(f, r, MISMATCH)]
    if not changed:
        return None
    return ["the identity details match the record"] + [f"the {r} does not match" for r in changed]


def _amount_inflation(f: FindingsByRole) -> list[str] | None:
    finding = f.get("amount")
    if finding is None or finding.status != MISMATCH or "higher" not in finding.reason:
        return None
    return [f"the declared {finding.field} is materially higher than the verified figure ({finding.reason.lower().rstrip('.')})"]


def _many_minor(f: FindingsByRole) -> list[str] | None:
    minors = [x.field for x in f.values() if x.status == MINOR]
    if len(minors) < 3:
        return None
    return [f"{len(minors)} fields have small discrepancies ({', '.join(minors)})"]


def _withheld(f: FindingsByRole) -> list[str] | None:
    missing = [x.field for x in f.values() if x.status == MISSING_DECLARED]
    if len(missing) < 2:
        return None
    return [f"{len(missing)} fields held on record were not declared ({', '.join(missing)})"]


def _location_mismatch(f: FindingsByRole) -> list[str] | None:
    finding = f.get("location")
    if finding is None or finding.status != MISMATCH or "apart" not in finding.reason:
        return None
    return [f"the recorded location is not where the applicant says they live ({finding.reason.lower().rstrip('.')})"]


DEFAULT_RULES: list[Rule] = [
    Rule(
        "R1", "Possible identity substitution", 40, _identity_substitution,
        "the applicant may be using another person's identifier or date of birth. Verify the holder of the identifier in person.",
    ),
    Rule(
        "R2", "Possible synthetic or borrowed identity", 30, _synthetic_identity,
        "the name may be attached to fabricated or borrowed identity details. Check the identifier with the issuing authority.",
        roles_needed=("name", "dob", "id"),
    ),
    Rule(
        "R3", "Contact details changed", 20, _contact_change,
        "contact details may have been changed without an update, which is a common step in account takeover. Confirm through a channel already on record.",
    ),
    Rule(
        "R4", "Possible inflated amount", 25, _amount_inflation,
        "the application may overstate income or value. Request primary evidence such as statements.",
        roles_needed=("amount",),
    ),
    Rule(
        "R5", "Pattern of small discrepancies", 10, _many_minor,
        "the discrepancies may be careless or deliberate. Individually minor, together they warrant a closer look.",
    ),
    Rule(
        "R6", "Information withheld", 15, _withheld,
        "the applicant may be withholding details that would link them to an existing record.",
    ),
    Rule(
        "R7", "Location does not match address", 25, _location_mismatch,
        "the applicant may not live or work at the declared address. Confirm with a mapped check or field visit before relying on it.",
        roles_needed=("location",),
    ),
]


def infer(findings: FindingsByRole, rules: list[Rule] | None = None) -> list[Inference]:
    results = []
    for rule in rules or DEFAULT_RULES:
        inference = rule.evaluate(findings)
        if inference:
            results.append(inference)
    return results
