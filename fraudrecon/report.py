"""Markdown and JSON reports, with personal data masked by default."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from .compare import MATCH
from .engine import CaseResult


def mask(value: str, role: str = "") -> str:
    value = str(value or "")
    if not value:
        return ""
    if role == "location":
        return "(hidden)"  # coordinates can reveal where someone lives
    if role == "amount":
        return value  # amounts do not identify a person on their own
    if role == "name":
        return " ".join(part[0].upper() + "." for part in value.split() if part)
    if len(value) <= 2:
        return "*" * len(value)
    return "*" * (len(value) - 2) + value[-2:]


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def to_markdown(results: list[CaseResult], unmatched: list[str], masked: bool = True) -> str:
    show = (lambda v, role="": mask(v, role)) if masked else (lambda v, role="": v)
    flagged = [r for r in results if r.score > 0]
    lines = [
        "# Reconciliation report",
        "",
        f"Generated {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC. "
        f"{len(results)} cases checked, {len(flagged)} flagged for review."
        + (" Personal data is masked; run with --no-mask to show it." if masked else ""),
        "",
        "> Flags are leads for a human investigator, not findings of fraud. "
        "Every flag lists the evidence behind it so it can be checked.",
        "",
        "## Summary",
        "",
        "| Case | Risk | Score | Patterns |",
        "| --- | --- | --- | --- |",
    ]
    for r in results:
        patterns = [i.title for i in r.inferences]
        if r.links:
            patterns.append(f"Shared details with {len({c for l in r.links for c in l.cases} - {r.case_id})} other case(s)")
        if not r.reference_found:
            patterns.append("No reference record")
        lines.append(f"| {_cell(r.case_id)} | {r.band} | {r.score} | {_cell('; '.join(patterns) or '-')} |")

    if unmatched:
        lines += ["", f"Reference records with no declared case: {', '.join(unmatched)}."]

    for r in flagged:
        lines += ["", f"## Case {r.case_id}: {r.band} risk ({r.score})", ""]
        if not r.reference_found:
            lines.append("No reference record was found for this case. Confirm that the applicant exists in the system of record.")
            continue
        if r.inferences:
            lines += ["**Reasoning**", ""]
            for i in r.inferences:
                lines.append(f"- **{i.rule_id} {i.title}.** {i.explain()}")
            lines.append("")
        for link in r.links:
            lines.append(f"- **Cross-case link.** {link.describe(r.case_id)}")
        discrepancies = [f for f in r.findings if f.status != MATCH]
        if discrepancies:
            if r.links:
                lines.append("")
            lines += [
                "**Discrepancies**",
                "",
                "| Field | Status | Declared | Record | Why |",
                "| --- | --- | --- | --- | --- |",
            ]
            for f in discrepancies:
                lines.append(
                    f"| {_cell(f.field)} | {f.status} | {_cell(show(f.declared, f.role))} | "
                    f"{_cell(show(f.reference, f.role))} | {_cell(f.reason)} |"
                )
    return "\n".join(lines) + "\n"


def to_json(results: list[CaseResult], unmatched: list[str], masked: bool = True) -> str:
    payload = {
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "masked": masked,
        "unmatched_reference": unmatched,
        "cases": [],
    }
    for r in results:
        case = r.to_dict()
        if masked:
            for f in case["findings"]:
                f["declared"] = mask(f["declared"], f["role"])
                f["reference"] = mask(f["reference"], f["role"])
            for l in case["links"]:
                l["value"] = mask(l["value"])
                l["names"] = [mask(x, "name") for x in l["names"]]
        payload["cases"].append(case)
    return json.dumps(payload, indent=2)
