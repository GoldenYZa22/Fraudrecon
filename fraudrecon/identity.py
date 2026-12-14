"""Synthetic identities and account takeover: identity, BVN and transaction history together.

A synthetic identity is stitched together from real and invented parts: a real
BVN with a different name or date of birth, a phone or device reused across
many "customers", a selfie that belongs to someone else. It often behaves well
at first, building trust with small repayments, then borrows big and vanishes
("bust-out"), or is used to pass stolen money through ("mule").

Account takeover runs the other way: a real customer's account is captured,
increasingly with AI help (cloned voices to talk staff into resets, deepfake
or replayed selfie videos to pass re-verification), then drained.

No single source shows either pattern. Identity checks show who someone
claims to be; transaction history shows how the account behaves. This check
reads both:

S1  Identity does not match BVN: declared details disagree with the BVN record.
S2  Shared identifiers: one BVN, ID, phone, device or selfie behind different names.
S3  New identity: the BVN was enrolled shortly before the application.
S4  Bust-out: small loans repaid on time, then a much larger loan and money out.
S5  Pass-through: money in from several senders, then most of it out within a day.
K1  Recovery then payout: a reset or contact change on a new device, followed
    quickly by a new beneficiary or money out.
K2  Biometric retries on a new device: failed selfie checks then a pass, on a
    device the customer has not used before.
K3  Unusual outflow: a transfer far above the customer's normal.

Personal data is masked in reports by default. A flag is a question for a
person to answer, not a finding of fraud.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import median

from .names import align
from .report import mask

WEIGHTS = {"S1": 35, "S2": 30, "S3": 10, "S4": 40, "S5": 35, "K1": 40, "K2": 35, "K3": 25}
TITLES = {
    "S1": "Identity does not match BVN", "S2": "Shared identifiers", "S3": "New identity",
    "S4": "Bust-out", "S5": "Pass-through", "K1": "Recovery then payout",
    "K2": "Biometric retries on a new device", "K3": "Unusual outflow",
}
CONTROLS = {
    "S1": "Verify identity against the BVN record before approval; refer partial matches to a person.",
    "S2": "Link applications on shared BVN, ID, phone, device and photo before approval.",
    "S3": "Apply lower limits and more checks to newly enrolled identities.",
    "S4": "Raise limits gradually, and hold large new loans for review after rapid growth.",
    "S5": "Hold outbound transfers that follow many inbound ones, and report suspected mule accounts.",
    "K1": "After a reset or contact change, delay new beneficiaries and payouts, and confirm by a channel already on record.",
    "K2": "Cap selfie retries, require liveness checks, and send repeated attempts on new devices to a person.",
    "K3": "Confirm unusually large transfers with the customer through a channel already on record.",
}
RECOVERY = {"password_reset", "phone_change", "email_change", "sim_swap"}
SHARED_FIELDS = (("bvn", "BVN"), ("id_number", "ID number"), ("phone", "phone"),
                 ("device_id", "device"), ("selfie_ref", "selfie"))


@dataclass
class Customer:
    customer_id: str
    name: str
    dob: str
    phone: str
    bvn: str
    id_number: str
    device_id: str
    selfie_ref: str
    applied_at: datetime


@dataclass
class BvnRecord:
    bvn: str
    name: str
    dob: str
    phone: str
    enrolled_on: date | None


@dataclass
class Event:
    customer_id: str
    at: datetime
    event: str
    device_id: str
    amount: float
    counterparty: str
    result: str


@dataclass
class IdentityFlag:
    rule_id: str
    customers: list[str]
    premises: list[str]
    conclusion: str
    at: datetime | None = None

    @property
    def title(self) -> str:
        return TITLES[self.rule_id]

    @property
    def weight(self) -> int:
        return WEIGHTS[self.rule_id]

    def explain(self) -> str:
        return f"Because {'; and '.join(self.premises)}, {self.conclusion}"

    def to_dict(self) -> dict:
        return {"rule_id": self.rule_id, "title": self.title, "customers": self.customers,
                "weight": self.weight, "explanation": self.explain(),
                "at": self.at.isoformat(sep=" ") if self.at else None}


@dataclass
class IdentityConfig:
    new_identity_days: int = 180
    recovery_window_hours: int = 24
    bustout_multiple: float = 3.0
    passthrough_senders: int = 3
    passthrough_share: float = 0.8
    outflow_multiple: float = 5.0
    masked: bool = True


def _dt(value: str, where: str) -> datetime:
    try:
        return datetime.fromisoformat(value.strip())
    except ValueError:
        raise ValueError(f"{where}: cannot read date and time '{value}'") from None


def _read(path, required: set[str]) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    missing = required - set(rows[0].keys() if rows else required)
    if missing:
        raise ValueError(f"{path}: missing column(s) {', '.join(sorted(missing))}")
    return rows


def load_customers(path) -> list[Customer]:
    rows = _read(path, {"customer_id", "name", "dob", "bvn", "applied_at"})
    return [Customer(r["customer_id"].strip(), r["name"].strip(), r["dob"].strip(), (r.get("phone") or "").strip(),
                     r["bvn"].strip(), (r.get("id_number") or "").strip(), (r.get("device_id") or "").strip(),
                     (r.get("selfie_ref") or "").strip(), _dt(r["applied_at"], f"{path} line {i + 2}"))
            for i, r in enumerate(rows)]


def load_bvn(path) -> dict[str, BvnRecord]:
    rows = _read(path, {"bvn", "name", "dob"})
    out = {}
    for r in rows:
        enrolled = (r.get("enrolled_on") or "").strip()
        out[r["bvn"].strip()] = BvnRecord(r["bvn"].strip(), r["name"].strip(), r["dob"].strip(),
                                          (r.get("phone") or "").strip(),
                                          date.fromisoformat(enrolled) if enrolled else None)
    return out


def load_events(path) -> list[Event]:
    rows = _read(path, {"customer_id", "timestamp", "event"})
    events = []
    for i, r in enumerate(rows):
        amount = (r.get("amount") or "").strip()
        events.append(Event(r["customer_id"].strip(), _dt(r["timestamp"], f"{path} line {i + 2}"),
                            r["event"].strip().lower(), (r.get("device_id") or "").strip(),
                            float(amount) if amount else 0.0, (r.get("counterparty") or "").strip(),
                            (r.get("result") or "").strip().lower()))
    return sorted(events, key=lambda e: e.at)


def _names_agree(a: str, b: str) -> bool:
    pairs, left, right = align(a.lower().split(), b.lower().split())
    return bool(pairs) and not left and not right


def _money(x: float) -> str:
    return f"{x:,.0f}"


def analyse(customers: list[Customer], bvn: dict[str, BvnRecord], events: list[Event],
            config: IdentityConfig | None = None) -> list[IdentityFlag]:
    cfg = config or IdentityConfig()
    m = (lambda v, role="": mask(v, role)) if cfg.masked else (lambda v, role="": v)
    flags: list[IdentityFlag] = []

    # S1, S3: each customer against the BVN record
    for c in customers:
        rec = bvn.get(c.bvn)
        if rec is None:
            flags.append(IdentityFlag("S1", [c.customer_id], [f"BVN {m(c.bvn)} was not found in the BVN records"],
                                      "the identity may be invented. Confirm the BVN before approval."))
            continue
        agree = {"name": _names_agree(c.name, rec.name), "date of birth": c.dob == rec.dob}
        if c.phone and rec.phone:
            agree["phone"] = c.phone == rec.phone
        wrong = [k for k, ok in agree.items() if not ok]
        if wrong:
            right = [k for k, ok in agree.items() if ok]
            listed = wrong[0] if len(wrong) == 1 else ", ".join(wrong[:-1]) + " and " + wrong[-1]
            premises = [f"the declared {listed} {'does' if len(wrong) == 1 else 'do'} not match the BVN record"]
            if right:
                premises.append(f"the {' and '.join(right)} {'does' if len(right) == 1 else 'do'} match")
                conclusion = ("real and invented details may have been combined into one identity. "
                              "Verify the person against the BVN holder.")
            else:
                conclusion = "someone may be using another person's BVN. Verify the person against the BVN holder."
            flags.append(IdentityFlag("S1", [c.customer_id], premises, conclusion))
        if rec.enrolled_on:
            age = (c.applied_at.date() - rec.enrolled_on).days
            if 0 <= age < cfg.new_identity_days:
                flags.append(IdentityFlag("S3", [c.customer_id],
                                          [f"the BVN was enrolled on {rec.enrolled_on} ({age} days before the application)"],
                                          "the identity has little history to confirm it. Apply lower limits and extra checks."))

    # S2: shared identifiers across different names
    for attr, label in SHARED_FIELDS:
        groups = defaultdict(list)
        for c in customers:
            if getattr(c, attr):
                groups[getattr(c, attr)].append(c)
        for value, group in groups.items():
            names = {c.name.lower() for c in group}
            if len(group) > 1 and len(names) > 1:
                ids = [c.customer_id for c in group]
                flags.append(IdentityFlag("S2", ids,
                                          [f"the same {label} ({m(value)}) is used by {len(group)} customers "
                                           f"({', '.join(ids)})", f"they give {len(names)} different names"],
                                          "one person or group may be behind several identities. Review the applications together."))

    # Transaction-history rules, per customer
    known_devices = {c.customer_id: {c.device_id} - {""} for c in customers}
    by_customer = defaultdict(list)
    for e in events:
        by_customer[e.customer_id].append(e)

    for cid, evs in by_customer.items():
        first_seen = {d: datetime.min for d in known_devices.get(cid, set())}
        outflows: list[float] = []
        loans: list[Event] = []
        repaid = 0
        for i, e in enumerate(evs):
            # A device counts as new on first use and for 24 hours after it
            start = first_seen.setdefault(e.device_id, e.at) if e.device_id else datetime.min
            new_device = bool(e.device_id) and e.at - start <= timedelta(hours=24)

            # K1: recovery on a new device, then a beneficiary or money out
            if e.event in RECOVERY and new_device:
                limit = e.at + timedelta(hours=cfg.recovery_window_hours)
                after = [x for x in evs[i + 1:] if x.at <= limit and x.event in {"beneficiary_add", "transfer_out"}]
                if after:
                    out = sum(x.amount for x in after if x.event == "transfer_out")
                    gap = after[0].at - e.at
                    what = {"sim_swap": "SIM swap"}.get(e.event, e.event.replace("_", " "))
                    premises = [f"a {what} was made from a device not used before ({m(e.device_id)})",
                                f"{len(after)} payout step(s) followed within {int(gap.total_seconds() // 60)} minutes"]
                    if out:
                        premises.append(f"{_money(out)} was transferred out")
                    flags.append(IdentityFlag("K1", [cid], premises,
                                              "the account may have been taken over. Contact the customer through a channel already on record.",
                                              e.at))

            # K2: failed selfie checks then a pass, on a new device
            if e.event == "selfie_check" and e.result == "pass" and new_device:
                fails = [x for x in evs[:i] if x.event == "selfie_check" and x.result == "fail"
                         and x.device_id == e.device_id and e.at - x.at <= timedelta(hours=24)]
                if len(fails) >= 2:
                    flags.append(IdentityFlag("K2", [cid],
                                              [f"{len(fails)} selfie checks failed on a device not used before ({m(e.device_id)})",
                                               "a later attempt on the same device passed"],
                                              "a replayed video, deepfake or lookalike may have been used. Send the attempts to a person for review.",
                                              e.at))

            # K3: a transfer far above the customer's normal
            if e.event == "transfer_out":
                if len(outflows) >= 3 and e.amount >= cfg.outflow_multiple * median(outflows):
                    premises = [f"{_money(e.amount)} was transferred out",
                                f"this is {e.amount / median(outflows):.0f} times the customer's usual transfer of {_money(median(outflows))}"]
                    if new_device:
                        premises.append("it came from a device not used before")
                    flags.append(IdentityFlag("K3", [cid], premises,
                                              "the transfer may not be the customer's. Confirm it with them through a channel already on record.",
                                              e.at))
                outflows.append(e.amount)

            # S4: on-time repayments, then a much larger loan and money out
            if e.event == "repayment" and e.result in {"", "on_time"}:
                repaid += 1
            if e.event == "loan_disbursed":
                if loans and repaid >= 2 and e.amount >= cfg.bustout_multiple * max(x.amount for x in loans):
                    out = [x for x in evs[i + 1:] if x.event == "transfer_out" and x.at - e.at <= timedelta(hours=48)]
                    later_repaid = any(x.event == "repayment" for x in evs[i + 1:])
                    if out and not later_repaid:
                        flags.append(IdentityFlag("S4", [cid],
                                                  [f"{repaid} earlier repayments were made on time on loans of up to {_money(max(x.amount for x in loans))}",
                                                   f"a new loan of {_money(e.amount)} was then disbursed",
                                                   f"{_money(sum(x.amount for x in out))} left the account within 48 hours, with no repayment since"],
                                                  "trust may have been built in order to borrow and disappear. Review how the limit grew.",
                                                  e.at))
                loans.append(e)

        # S5: many senders in, most of it out, within a day (one flag per customer)
        ins = [e for e in evs if e.event == "transfer_in"]
        for j, first in enumerate(ins):
            window = [x for x in ins[j:] if x.at - first.at <= timedelta(hours=24)]
            senders = {x.counterparty for x in window if x.counterparty}
            if len(senders) < cfg.passthrough_senders:
                continue
            total_in = sum(x.amount for x in window)
            out = sum(x.amount for x in evs if x.event == "transfer_out"
                      and first.at <= x.at <= window[-1].at + timedelta(hours=24))
            if total_in and out >= cfg.passthrough_share * total_in:
                flags.append(IdentityFlag("S5", [cid],
                                          [f"{_money(total_in)} came in from {len(senders)} different senders within a day",
                                           f"{_money(out)} ({out / total_in:.0%}) went out again within a day"],
                                          "the account may be used to pass on stolen money (a mule account). Review the senders and receivers.",
                                          first.at))
                break

    return flags


def customer_scores(flags: list[IdentityFlag]) -> dict[str, int]:
    scores: dict[str, int] = defaultdict(int)
    seen = set()
    for f in flags:
        for cid in f.customers:
            if (cid, f.rule_id) not in seen:
                seen.add((cid, f.rule_id))
                scores[cid] += f.weight
    return {k: min(v, 100) for k, v in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))}


def to_markdown(flags: list[IdentityFlag]) -> str:
    scores = customer_scores(flags)
    lines = ["# Synthetic identity and account takeover check", "",
             f"{len(flags)} flag(s) across {len(scores)} customer(s).", "",
             "> Identity details are masked. A flag is a question for a person to answer, not a finding of fraud. "
             "Look for innocent explanations first: a new phone, a family member's device, a genuine large purchase.", ""]
    if not flags:
        return "\n".join(lines + ["No flags."]) + "\n"
    lines += ["## Customers to review", "", "| Customer | Score | Flags |", "| --- | ---: | --- |"]
    for cid, score in scores.items():
        rules = sorted({f"{f.rule_id} {f.title}" for f in flags if cid in f.customers})
        lines.append(f"| {cid} | {score} | {', '.join(rules)} |")
    lines += ["", "## Flags", ""]
    for f in sorted(flags, key=lambda f: (f.customers, f.rule_id)):
        when = f", {f.at:%Y-%m-%d %H:%M}" if f.at else ""
        lines.append(f"- **{f.rule_id} {f.title}** ({', '.join(f.customers)}{when}): {f.explain()}")
    lines += ["", "## Controls that would close these gaps", "", "| Rule | Control |", "| --- | --- |"]
    for rid in sorted({f.rule_id for f in flags}):
        lines.append(f"| {rid} {TITLES[rid]} | {CONTROLS[rid]} |")
    return "\n".join(lines) + "\n"
