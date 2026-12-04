"""Insider-risk view: control gaps first, people second.

Insider fraud succeeds where one person can act alone, act unseen, or act
under someone else's name. This view looks for those gaps in an access
register and staff list, then adds the behavioural flags from the timeline
and payments checks, so investigators see which weak controls each flag
passed through.

Control gaps:
G1  Shared account: one login used by more than one person, so no action can
    be traced to an individual.
G2  Leaver with access: an account still active after its owner left.
G3  Privileged account outside the vault: an admin-level login whose password
    is not held in a password vault.
G4  Dormant privileged account: an admin-level login unused for months.
G5  Toxic combination: one person can both collect money and reconcile it,
    or both change bank details and approve payouts.
G6  Access not limited to portfolio: the timeline check found staff acting on
    accounts assigned to someone else, so the system allowed it.
G7  Manual approvals without a second approver: the payments check found
    reconciliations approved by one person alone.

The report leads with controls to fix. It is designed to strengthen
processes, not to monitor staff, and it uses only work access records.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

TOXIC = [
    ({"collect", "reconcile"}, "collect money and reconcile the same accounts"),
    ({"change_bank", "approve_payout"}, "change bank details and approve payouts"),
    ({"create_customer", "approve_loan"}, "create customers and approve their loans"),
]

FIXES = {
    "G1": ("Access", "Replace each shared login with personal accounts; vault any account that must stay shared."),
    "G2": ("Access", "Disable access on a leaver's last day, as a step in the exit process."),
    "G3": ("Access", "Move admin-level passwords into a vault with check-out records and rotation."),
    "G4": ("Access", "Disable dormant admin accounts, and review privileged access every quarter."),
    "G5": ("Process", "Split the duties between different people, or require a second approver for one of them."),
    "G6": ("Access", "Limit each person's access to their own portfolio, with a recorded handover for cover."),
    "G7": ("Process", "Make a second approver mandatory in the system for every manual reconciliation."),
}


@dataclass
class Account:
    account: str
    owners: list[str]
    permissions: set[str]
    privileged: bool
    vaulted: bool
    active: bool
    last_login: date | None


@dataclass
class Staff:
    staff_id: str
    role: str
    status: str
    left: date | None


@dataclass
class Gap:
    rule_id: str
    title: str
    subject: str
    people: list[str]
    detail: str

    @property
    def layer(self) -> str:
        return FIXES[self.rule_id][0]

    @property
    def fix(self) -> str:
        return FIXES[self.rule_id][1]

    def to_dict(self) -> dict:
        return {"rule_id": self.rule_id, "title": self.title, "subject": self.subject, "people": self.people,
                "detail": self.detail, "layer": self.layer, "fix": self.fix}


@dataclass
class Person:
    staff_id: str
    gaps: list[str] = field(default_factory=list)
    behaviour: list[str] = field(default_factory=list)
    behaviour_score: int = 0


def _yes(value: str | None) -> bool:
    return (value or "").strip().lower() in {"yes", "y", "true", "1"}


def _date(value: str | None) -> date | None:
    raw = (value or "").strip()
    return datetime.strptime(raw[:10], "%Y-%m-%d").date() if raw else None


def load_accounts(path) -> list[Account]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = {"account", "owners"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"'{path}' is missing column(s): {', '.join(sorted(missing))}.")
        out = []
        for line, r in enumerate(reader, start=2):
            try:
                out.append(Account(
                    r["account"].strip(),
                    [o.strip() for o in r["owners"].split(";") if o.strip()],
                    {p.strip().lower() for p in (r.get("permissions") or "").split(";") if p.strip()},
                    _yes(r.get("privileged")), _yes(r.get("vaulted")),
                    (r.get("status") or "active").strip().lower() != "disabled",
                    _date(r.get("last_login"))))
            except ValueError as exc:
                raise ValueError(f"{path}, line {line}: {exc}") from exc
        return out


def load_staff(path) -> dict[str, Staff]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "staff_id" not in reader.fieldnames:
            raise ValueError(f"'{path}' needs a staff_id column.")
        return {r["staff_id"].strip(): Staff(r["staff_id"].strip(), (r.get("role") or "").strip(),
                                             (r.get("status") or "active").strip().lower(), _date(r.get("left_date")))
                for r in reader}


def load_behaviour(path, kind: str) -> dict[str, list[tuple[str, int]]]:
    """Read a --json report from `fraudrecon timeline` or `fraudrecon payments`: person -> [(rule title, weight)]."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for f in data.get("flags", []):
        who = f.get("agent") if kind == "timeline" else f.get("approver")
        if who:
            out[who].append((f"{f['rule_id']} {f['title']}", int(f.get("weight", 0))))
    return out


def analyse(accounts: list[Account], staff: dict[str, Staff], behaviour: dict[str, list[tuple[str, int]]] | None = None,
            today: date | None = None, dormant_days: int = 90) -> tuple[list[Gap], dict[str, Person]]:
    today = today or date.today()
    behaviour = behaviour or {}
    gaps: list[Gap] = []

    for a in accounts:
        if not a.active:
            continue
        if len(a.owners) > 1:
            gaps.append(Gap("G1", "Shared account", a.account, a.owners,
                            f"login '{a.account}' is used by {len(a.owners)} people ({', '.join(a.owners)}), so its actions cannot be traced to one person"))
        for owner in a.owners:
            s = staff.get(owner)
            if s and s.status == "leaver":
                when = f" on {s.left}" if s.left else ""
                gaps.append(Gap("G2", "Leaver with access", a.account, [owner],
                                f"{owner} left{when}, but login '{a.account}' is still active"))
        if a.privileged and not a.vaulted:
            gaps.append(Gap("G3", "Privileged account outside the vault", a.account, a.owners,
                            f"admin-level login '{a.account}' is not held in a password vault"))
        if a.privileged and a.last_login and (today - a.last_login).days > dormant_days:
            gaps.append(Gap("G4", "Dormant privileged account", a.account, a.owners,
                            f"admin-level login '{a.account}' has not been used since {a.last_login} ({(today - a.last_login).days} days)"))

    perms: dict[str, set[str]] = defaultdict(set)
    for a in accounts:
        if a.active:
            for owner in a.owners:
                perms[owner] |= a.permissions
    for person, p in sorted(perms.items()):
        for combo, words in TOXIC:
            if combo <= p:
                gaps.append(Gap("G5", "Toxic combination", person, [person],
                                f"{person} can {words}, so one person could commit and conceal a fraud"))

    # Gaps evidenced by behaviour: the system let these actions through
    for who, items in sorted(behaviour.items()):
        titles = {t.split(" ")[0] for t, _ in items}
        if "T2" in titles:
            gaps.append(Gap("G6", "Access not limited to portfolio", who, [who],
                            f"{who} was able to act on accounts assigned to someone else"))
        if "A3" in titles:
            gaps.append(Gap("G7", "Manual approvals without a second approver", who, [who],
                            f"the system let {who} approve manual reconciliations alone"))

    people: dict[str, Person] = {}
    for g in gaps:
        for p in g.people:
            people.setdefault(p, Person(p)).gaps.append(f"{g.rule_id} {g.title}")
    for who, items in behaviour.items():
        person = people.setdefault(who, Person(who))
        for title, weight in items:
            person.behaviour.append(title)
            person.behaviour_score += weight
    for person in people.values():
        person.behaviour_score = min(person.behaviour_score, 100)
    return gaps, people


def to_markdown(gaps: list[Gap], people: dict[str, Person]) -> str:
    by_rule = defaultdict(list)
    for g in gaps:
        by_rule[g.rule_id].append(g)
    lines = [
        "# Insider-risk view",
        "",
        f"{len(gaps)} control gaps found. Fix these first: they are what lets one person act alone, unseen or under another name.",
        "",
        "> This view is built from work access records and the outputs of other fraudrecon checks. It is for strengthening "
        "processes and supporting fair investigations, not for monitoring staff. A flag is a question, not a finding.",
        "",
        "## Controls to fix",
        "",
        "| Gap | Layer | How many | Fix |",
        "| --- | --- | --- | --- |",
    ]
    for rule in sorted(by_rule):
        g = by_rule[rule][0]
        lines.append(f"| {rule} {g.title} | {g.layer} | {len(by_rule[rule])} | {g.fix} |")
    lines += ["", "### Details", ""]
    for g in sorted(gaps, key=lambda g: (g.rule_id, g.subject)):
        lines.append(f"- **{g.rule_id} {g.title}.** Because {g.detail}.")

    flagged = [p for p in people.values() if p.behaviour]
    if flagged:
        lines += ["", "## Where behaviour flags meet control gaps", "",
                  "Behaviour flags from the timeline and payments checks, beside the control gaps each person's access passes through. "
                  "A flag that passed through a gap shows which control would have stopped it.", "",
                  "| Person | Behaviour score | Behaviour flags | Control gaps on their access |",
                  "| --- | --- | --- | --- |"]
        for p in sorted(flagged, key=lambda p: (-p.behaviour_score, p.staff_id)):
            beh = ", ".join(sorted(set(p.behaviour)))
            gaps_txt = ", ".join(sorted(set(p.gaps))) or "none found"
            lines.append(f"| {p.staff_id} | {p.behaviour_score} | {beh} | {gaps_txt} |")
    return "\n".join(lines) + "\n"
