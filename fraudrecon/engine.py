"""Runs a reconciliation: load records, compare, infer, link, score."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

from .compare import Finding, compare_field
from .linker import LINK_WEIGHT, Link, find_links
from .rules import Inference, infer

DEFAULT_ROLE = {"date": "dob"}


@dataclass
class CaseResult:
    case_id: str
    findings: list[Finding]
    inferences: list[Inference]
    links: list[Link] = field(default_factory=list)
    reference_found: bool = True

    @property
    def score(self) -> int:
        total = sum(i.weight for i in self.inferences) + LINK_WEIGHT * len(self.links)
        if not self.reference_found:
            total += 20
        return min(total, 100)

    @property
    def band(self) -> str:
        if self.score >= 50:
            return "high"
        if self.score >= 25:
            return "medium"
        return "low"

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "score": self.score,
            "band": self.band,
            "reference_found": self.reference_found,
            "findings": [f.to_dict() for f in self.findings],
            "inferences": [i.to_dict() for i in self.inferences],
            "links": [l.to_dict() for l in self.links],
        }


def load_config(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        config = json.load(fh)
    if "key" not in config or "fields" not in config:
        raise ValueError("Config needs a 'key' column and a list of 'fields'.")
    for spec in config["fields"]:
        if "column" not in spec or "type" not in spec:
            raise ValueError(f"Each field needs 'column' and 'type': {spec}")
        spec.setdefault("role", DEFAULT_ROLE.get(spec["type"], spec["type"]))
    return config


def load_records(path: str | Path, key: str) -> dict[str, dict[str, str]]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None or key not in reader.fieldnames:
            raise ValueError(f"'{path}' has no '{key}' column.")
        records: dict[str, dict[str, str]] = {}
        for row in reader:
            case_id = (row.get(key) or "").strip()
            if not case_id:
                continue
            if case_id in records:
                raise ValueError(f"Duplicate {key} '{case_id}' in '{path}'.")
            records[case_id] = row
    return records


def reconcile(
    declared: dict[str, dict[str, str]],
    reference: dict[str, dict[str, str]],
    config: dict,
) -> list[CaseResult]:
    fields = config["fields"]
    name_column = next((f["column"] for f in fields if f["role"] == "name"), None)
    results: dict[str, CaseResult] = {}

    for case_id, record in declared.items():
        ref = reference.get(case_id)
        if ref is None:
            results[case_id] = CaseResult(case_id, [], [], reference_found=False)
            continue
        findings = [
            compare_field(
                spec["column"], spec["type"], spec["role"],
                record.get(spec["column"]), ref.get(spec["column"]),
                tolerance=spec.get("tolerance"),
            )
            for spec in fields
        ]
        by_role = {f.role: f for f in findings}
        results[case_id] = CaseResult(case_id, findings, infer(by_role))

    for link in find_links(declared, fields, name_column):
        for case_id in link.cases:
            results[case_id].links.append(link)

    return sorted(results.values(), key=lambda r: (-r.score, r.case_id))


def unmatched_reference(declared: dict, reference: dict) -> list[str]:
    return sorted(set(reference) - set(declared))


__all__ = ["CaseResult", "load_config", "load_records", "reconcile", "unmatched_reference"]
