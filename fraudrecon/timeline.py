"""Timeline correlation for insider-fraud investigations.

Merges events from independent sources (activity logs, transaction data, call
records, tickets) into one timeline, corrects known clock drift, and flags
patterns worth a human look:

T1  Action straight after contact: a sensitive action by an agent within
    minutes of a call that agent took or made, especially with a number
    not registered to the account.
T2  Access outside portfolio: an agent acting on an account assigned to
    someone else.
T3  Out-of-hours activity: sensitive actions outside working hours.
T4  Unexplained change: a sensitive change with no call, ticket or customer
    request for that account shortly before it.
T5  Cluster: one agent acting on several accounts later confirmed as fraud.

Like the rest of fraudrecon, every flag states its premises. A timeline shows
what happened in sequence; it does not prove who was at the keyboard.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from pathlib import Path

from . import normalize as n

SENSITIVE_ACTIONS = {
    "edit", "update", "change_bank", "change_phone", "change_address", "change_email",
    "approve", "disburse", "export", "reset_device", "override",
}
CONTACT_ACTIONS = {"call_in", "call_out", "call"}
REQUEST_ACTIONS = {"request", "ticket", "complaint"}

WEIGHTS = {"T1": 35, "T2": 30, "T3": 15, "T4": 20, "T5": 40}

TIMESTAMP_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M"]


@dataclass
class Event:
    when: datetime
    source: str
    agent: str
    account: str
    action: str
    counterparty: str = ""
    details: str = ""
    raw_time: str = ""

    @property
    def is_sensitive(self) -> bool:
        return self.action in SENSITIVE_ACTIONS

    @property
    def is_contact(self) -> bool:
        return self.action in CONTACT_ACTIONS

    @property
    def is_request(self) -> bool:
        return self.action in REQUEST_ACTIONS or self.source in {"ticket", "tickets"}

    def to_dict(self) -> dict:
        return {
            "time": self.when.isoformat(sep=" "),
            "source": self.source,
            "agent": self.agent,
            "account": self.account,
            "action": self.action,
            "counterparty": self.counterparty,
            "details": self.details,
        }


@dataclass
class Flag:
    rule_id: str
    title: str
    agent: str
    account: str
    premises: list[str]
    conclusion: str
    events: list[Event] = field(default_factory=list)

    @property
    def weight(self) -> int:
        return WEIGHTS[self.rule_id]

    def explain(self) -> str:
        return f"Because {'; and '.join(self.premises)}, {self.conclusion}"

    def to_dict(self) -> dict:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "agent": self.agent,
            "account": self.account,
            "weight": self.weight,
            "explanation": self.explain(),
            "events": [e.to_dict() for e in self.events],
        }


@dataclass
class TimelineConfig:
    window_minutes: int = 15
    request_window_minutes: int = 24 * 60
    work_start: time = time(8, 0)
    work_end: time = time(18, 0)
    weekends_off: bool = True
    cluster_min: int = 2
    offsets: dict[str, int] = field(default_factory=dict)  # source -> seconds to add


def parse_time(value: str) -> datetime:
    raw = (value or "").strip()
    for fmt in TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unreadable timestamp '{value}'. Use YYYY-MM-DD HH:MM:SS.")


def parse_hours(value: str) -> tuple[time, time]:
    try:
        start, end = value.split("-")
        return (datetime.strptime(start.strip(), "%H:%M").time(),
                datetime.strptime(end.strip(), "%H:%M").time())
    except ValueError as exc:
        raise ValueError(f"Working hours must look like 08:00-18:00, got '{value}'.") from exc


def parse_offset(value: str) -> tuple[str, int]:
    """'calls=+120' -> ('calls', 120): add 120 seconds to every 'calls' timestamp."""
    try:
        source, seconds = value.split("=")
        return source.strip(), int(seconds)
    except ValueError as exc:
        raise ValueError(f"Clock offset must look like calls=+120, got '{value}'.") from exc


def load_events(path: str | Path, offsets: dict[str, int] | None = None) -> list[Event]:
    """Load events from a CSV with columns: timestamp, agent, account, action,
    and optionally source, counterparty, details. Without a source column the
    file name (e.g. calls.csv -> 'calls') is used."""
    offsets = offsets or {}
    default_source = Path(path).stem.lower()
    events = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        required = {"timestamp", "agent", "account", "action"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"'{path}' is missing column(s): {', '.join(sorted(missing))}.")
        for line, row in enumerate(reader, start=2):
            source = (row.get("source") or default_source).strip().lower()
            try:
                when = parse_time(row["timestamp"])
            except ValueError as exc:
                raise ValueError(f"{path}, line {line}: {exc}") from exc
            when += timedelta(seconds=offsets.get(source, 0))
            events.append(Event(
                when=when,
                source=source,
                agent=(row.get("agent") or "").strip(),
                account=(row.get("account") or "").strip(),
                action=(row.get("action") or "").strip().lower(),
                counterparty=(row.get("counterparty") or "").strip(),
                details=(row.get("details") or "").strip(),
                raw_time=row["timestamp"],
            ))
    return events


def load_assignments(path: str | Path) -> dict[str, dict[str, str]]:
    """account -> {'agent': ..., 'phone': ...}"""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or not {"account", "agent"} <= set(reader.fieldnames):
            raise ValueError(f"'{path}' needs 'account' and 'agent' columns.")
        return {row["account"].strip(): {"agent": row["agent"].strip(), "phone": (row.get("phone") or "").strip()}
                for row in reader if row.get("account")}


def load_incidents(path: str | Path) -> set[str]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or "account" not in reader.fieldnames:
            raise ValueError(f"'{path}' needs an 'account' column.")
        return {row["account"].strip() for row in reader if row.get("account")}


def _fmt(t: datetime) -> str:
    return t.strftime("%Y-%m-%d %H:%M")


def _out_of_hours(t: datetime, config: TimelineConfig) -> bool:
    if config.weekends_off and t.weekday() >= 5:
        return True
    return not (config.work_start <= t.time() < config.work_end)


def analyse(
    events: list[Event],
    assignments: dict[str, dict[str, str]] | None = None,
    incidents: set[str] | None = None,
    config: TimelineConfig | None = None,
) -> list[Flag]:
    config = config or TimelineConfig()
    assignments = assignments or {}
    incidents = incidents or set()
    events = sorted(events, key=lambda e: e.when)
    window = timedelta(minutes=config.window_minutes)
    request_window = timedelta(minutes=config.request_window_minutes)
    flags: list[Flag] = []

    contacts_by_agent: dict[str, list[Event]] = defaultdict(list)
    contacts_by_account: dict[str, list[Event]] = defaultdict(list)
    has_contact_source = False
    for e in events:
        if e.is_contact or e.is_request:
            has_contact_source = True
            if e.agent:
                contacts_by_agent[e.agent].append(e)
            if e.account:
                contacts_by_account[e.account].append(e)

    for e in events:
        if not e.is_sensitive:
            continue

        # T1: action straight after contact
        recent = [c for c in contacts_by_agent.get(e.agent, [])
                  if c.is_contact and timedelta(0) <= e.when - c.when <= window]
        call = recent[-1] if recent else None
        registered = n.phone(assignments.get(e.account, {}).get("phone", ""))
        caller = n.phone(call.counterparty) if call else ""
        speaking_to_holder = bool(registered and caller and caller == registered)
        if call and not speaking_to_holder:  # a call with the account holder is expected
            minutes = int((e.when - call.when).total_seconds() // 60)
            premises = [
                f"agent {e.agent} was on a call ({call.action.replace('_', ' ')}) at {_fmt(call.when)}",
                f"{minutes} minute{'s' if minutes != 1 else ''} later the same agent performed '{e.action}' on account {e.account}",
            ]
            if registered and caller:
                premises.append("the number on that call is not the one registered to the account")
            flags.append(Flag(
                "T1", "Action straight after contact", e.agent, e.account, premises,
                "the change may have been made on someone's instructions. Identify who was on the call and whether the customer asked for the change.",
                [call, e],
            ))

        # T2: outside portfolio
        assigned = assignments.get(e.account, {}).get("agent")
        if assigned and e.agent and assigned != e.agent:
            flags.append(Flag(
                "T2", "Access outside portfolio", e.agent, e.account,
                [f"account {e.account} is assigned to {assigned}",
                 f"agent {e.agent} performed '{e.action}' on it at {_fmt(e.when)}"],
                "there may be no business reason for this access. Check for a handover, cover arrangement or request.",
                [e],
            ))

        # T3: out of hours
        if _out_of_hours(e.when, config):
            flags.append(Flag(
                "T3", "Out-of-hours activity", e.agent, e.account,
                [f"agent {e.agent} performed '{e.action}' on account {e.account} at {_fmt(e.when)}",
                 "that is outside working hours"],
                "the activity may have been timed to avoid supervision. Check shift records and whether the login was the agent's own.",
                [e],
            ))

        # T4: unexplained change (only meaningful if contact or request data was supplied)
        if has_contact_source and e.action != "export":
            prior = [c for c in contacts_by_account.get(e.account, [])
                     if timedelta(0) <= e.when - c.when <= request_window]
            if not prior:
                hours = config.request_window_minutes // 60
                flags.append(Flag(
                    "T4", "Unexplained change", e.agent, e.account,
                    [f"agent {e.agent} performed '{e.action}' on account {e.account} at {_fmt(e.when)}",
                     f"there is no call, ticket or request for that account in the previous {hours} hours"],
                    "the change has no visible trigger. Ask what prompted it and look for evidence outside these records.",
                    [e],
                ))

    # T5: clusters across confirmed incident accounts
    if incidents:
        touched: dict[str, set[str]] = defaultdict(set)
        for e in events:
            if e.agent and e.account in incidents and (e.is_sensitive or e.action == "view"):
                touched[e.agent].add(e.account)
        for agent, accounts in sorted(touched.items()):
            if len(accounts) >= config.cluster_min:
                flags.append(Flag(
                    "T5", "Cluster across incidents", agent, ", ".join(sorted(accounts)),
                    [f"{len(incidents)} accounts are confirmed incidents",
                     f"agent {agent} viewed or changed {len(accounts)} of them ({', '.join(sorted(accounts))})"],
                    "the agent is a common thread worth examining. Rule out innocent explanations such as a shared queue or team role.",
                    [e for e in events if e.agent == agent and e.account in accounts],
                ))

    return flags


def agent_scores(flags: list[Flag]) -> dict[str, int]:
    scores: dict[str, int] = defaultdict(int)
    for f in flags:
        scores[f.agent] += f.weight
    return {a: min(s, 100) for a, s in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))}


def to_markdown(events: list[Event], flags: list[Flag], config: TimelineConfig,
                incidents: set[str] | None = None, masked: bool = True) -> str:
    from .report import mask

    def cp(value: str) -> str:
        return mask(value, "phone") if masked and value else (value or "-")

    scores = agent_scores(flags)
    lines = [
        "# Timeline report",
        "",
        f"{len(events)} events from {len({e.source for e in events})} sources: "
        f"{', '.join(sorted({e.source for e in events}))}. {len(flags)} flags across {len(scores)} agents.",
        "",
        "> A timeline shows sequence, not guilt. Clocks drift, logins get shared and some roles touch more "
        "risky accounts. Treat each flag as a question to answer, give the agent a chance to explain, "
        "and follow your organisation's policy and data protection rules.",
        "",
    ]
    if config.offsets:
        applied = ", ".join(f"{s} {'+' if v >= 0 else ''}{v}s" for s, v in config.offsets.items())
        lines += [f"Clock corrections applied: {applied}.", ""]

    lines += ["## Agents", "", "| Agent | Score | Flags |", "| --- | --- | --- |"]
    for agent, score in scores.items():
        titles = sorted({f"{f.rule_id} {f.title}" for f in flags if f.agent == agent})
        lines.append(f"| {agent} | {score} | {'; '.join(titles)} |")

    lines += ["", "## Flags", ""]
    for f in sorted(flags, key=lambda f: (-f.weight, f.agent)):
        lines.append(f"- **{f.rule_id} {f.title}** ({f.agent}, {f.account}). {f.explain()}")

    focus = sorted(incidents) if incidents else sorted({f.account for f in flags if f.rule_id in {"T1", "T2"}})
    for account in focus:
        linked = {id(x) for f in flags if f.account == account for x in f.events}
        rows = [e for e in sorted(events, key=lambda e: e.when) if e.account == account or id(e) in linked]
        if not rows:
            continue
        lines += ["", f"## Timeline: account {account}", "",
                  "| Time | Source | Agent | Action | Counterparty | Details |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for e in rows:
            lines.append(f"| {e.when:%Y-%m-%d %H:%M:%S} | {e.source} | {e.agent or '-'} | {e.action} | "
                         f"{cp(e.counterparty)} | {e.details.replace('|', '/') or '-'} |")
    return "\n".join(lines) + "\n"
