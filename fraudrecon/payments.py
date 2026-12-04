"""Reconciliation audit: who marked a loan as paid, and did the money arrive?

In a collusion scheme, a staff member with reconciliation access marks a
customer's loan as repaid without any payment reaching the company, and takes
cash from the customer privately. The approval is recorded under the staff
member's own access, and the bank or payment-gateway ledger shows no money.
Matching the two exposes the scheme:

A1  Paid with no money: marked paid, but no matching payment in the ledger.
A2  Amount short: a payment matched, but for less than was marked paid.
A3  No second approver: a manual reconciliation approved by one person alone.
A4  Approver pattern: one staff member behind several unmatched reconciliations.
A5  Repeat pairing: one staff member manually reconciling several loans of the
    same customer.
A6  Out of hours: a manual reconciliation at night or at a weekend.
A7  Re-borrowing: a customer whose loan was marked paid without money then
    received a new loan.
A8  Known link: the staff member and customer are linked in investigation
    records (calls, messages, social media).

A flag is a question for a person to answer, not a finding of fraud.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from pathlib import Path

WEIGHTS = {"A1": 45, "A2": 30, "A3": 10, "A4": 30, "A5": 25, "A6": 15, "A7": 20, "A8": 35}


@dataclass
class Loan:
    loan_id: str
    customer_id: str
    amount: float
    disbursed_at: datetime


@dataclass
class Reconciliation:
    rec_id: str
    loan_id: str
    marked_at: datetime
    amount: float
    approver: str
    method: str
    reference: str
    second_approver: str


@dataclass
class Payment:
    reference: str
    loan_id: str
    amount: float
    received_at: datetime


@dataclass
class AuditFlag:
    rule_id: str
    title: str
    approver: str
    loan_ids: list[str]
    premises: list[str]
    conclusion: str

    @property
    def weight(self) -> int:
        return WEIGHTS[self.rule_id]

    def explain(self) -> str:
        return f"Because {'; and '.join(self.premises)}, {self.conclusion}"

    def to_dict(self) -> dict:
        return {"rule_id": self.rule_id, "title": self.title, "approver": self.approver,
                "loans": self.loan_ids, "weight": self.weight, "explanation": self.explain()}


@dataclass
class AuditConfig:
    match_days: int = 3
    second_approver_above: float = 0.0
    work_start: time = time(8, 0)
    work_end: time = time(18, 0)
    reborrow_days: int = 60
    pattern_min: int = 2


def _dt(value: str, line_ref: str) -> datetime:
    raw = (value or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    raise ValueError(f"{line_ref}: unreadable date or time '{value}'. Use YYYY-MM-DD HH:MM.")


def _read(path, required):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = set(required) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"'{path}' is missing column(s): {', '.join(sorted(missing))}.")
        return [(i, row) for i, row in enumerate(reader, start=2)]


def load_loans(path) -> dict[str, Loan]:
    rows = _read(path, {"loan_id", "customer_id", "amount", "disbursed_at"})
    return {r["loan_id"].strip(): Loan(r["loan_id"].strip(), r["customer_id"].strip(), float(r["amount"]),
                                        _dt(r["disbursed_at"], f"{path}, line {i}")) for i, r in rows}


def load_reconciliations(path) -> list[Reconciliation]:
    rows = _read(path, {"rec_id", "loan_id", "marked_at", "amount", "approver", "method"})
    return [Reconciliation(r["rec_id"].strip(), r["loan_id"].strip(), _dt(r["marked_at"], f"{path}, line {i}"),
                           float(r["amount"]), r["approver"].strip(), r["method"].strip().lower(),
                           (r.get("reference") or "").strip(), (r.get("second_approver") or "").strip())
            for i, r in rows]


def load_payments(path) -> list[Payment]:
    rows = _read(path, {"reference", "amount", "received_at"})
    return [Payment(r["reference"].strip(), (r.get("loan_id") or "").strip(), float(r["amount"]),
                    _dt(r["received_at"], f"{path}, line {i}")) for i, r in rows]


def load_links(path) -> set[tuple[str, str]]:
    """(approver, customer_id) pairs known to be in contact."""
    rows = _read(path, {"approver", "customer_id"})
    return {(r["approver"].strip(), r["customer_id"].strip()) for _, r in rows}


def _match(rec: Reconciliation, payments: list[Payment], used: set[int], window: timedelta) -> Payment | None:
    """By reference first, then by loan and date window."""
    if rec.reference:
        for idx, p in enumerate(payments):
            if idx not in used and p.reference == rec.reference:
                used.add(idx)
                return p
    for idx, p in enumerate(payments):
        if idx not in used and p.loan_id == rec.loan_id and abs(p.received_at - rec.marked_at) <= window:
            used.add(idx)
            return p
    return None


def analyse(loans: dict[str, Loan], recs: list[Reconciliation], payments: list[Payment],
            links: set[tuple[str, str]] | None = None, config: AuditConfig | None = None
            ) -> tuple[list[AuditFlag], dict[str, dict]]:
    config = config or AuditConfig()
    links = links or set()
    flags: list[AuditFlag] = []
    used: set[int] = set()
    window = timedelta(days=config.match_days)
    unmatched: list[Reconciliation] = []
    summary: dict[str, dict] = defaultdict(lambda: {"reconciliations": 0, "manual": 0, "unmatched": 0, "flags": 0})

    for rec in sorted(recs, key=lambda r: r.marked_at):
        loan = loans.get(rec.loan_id)
        cust = loan.customer_id if loan else "unknown"
        s = summary[rec.approver]
        s["reconciliations"] += 1
        manual = rec.method == "manual"
        s["manual"] += manual
        pay = _match(rec, payments, used, window)
        if pay is None:
            unmatched.append(rec)
            s["unmatched"] += 1
            flags.append(AuditFlag("A1", "Paid with no money", rec.approver, [rec.loan_id],
                [f"loan {rec.loan_id} (customer {cust}) was marked paid for {rec.amount:,.0f} by {rec.approver} on {rec.marked_at:%Y-%m-%d %H:%M}",
                 f"no payment with that reference, or for that loan within {config.match_days} days, appears in the payment records"],
                "the loan may have been closed without the money reaching the company. Trace the payment with the customer and the bank."))
        elif pay.amount + 0.01 < rec.amount:
            flags.append(AuditFlag("A2", "Amount short", rec.approver, [rec.loan_id],
                [f"loan {rec.loan_id} was marked paid for {rec.amount:,.0f} by {rec.approver}",
                 f"the matching payment {pay.reference} was only {pay.amount:,.0f}"],
                "the balance may have been written off without authority. Check who approved the difference."))
        if manual and not rec.second_approver and rec.amount > config.second_approver_above:
            flags.append(AuditFlag("A3", "No second approver", rec.approver, [rec.loan_id],
                [f"loan {rec.loan_id} was reconciled manually by {rec.approver} alone"],
                "one person could close a loan without anyone checking. Require a second approver for manual reconciliations."))
        if manual and (rec.marked_at.weekday() >= 5 or not (config.work_start <= rec.marked_at.time() < config.work_end)):
            flags.append(AuditFlag("A6", "Out of hours", rec.approver, [rec.loan_id],
                [f"{rec.approver} manually reconciled loan {rec.loan_id} at {rec.marked_at:%A %H:%M}",
                 "that is outside normal working hours"],
                "the action may have been timed to avoid oversight. Check whether the approver was on shift."))
        if loan and (rec.approver, loan.customer_id) in links:
            flags.append(AuditFlag("A8", "Known link", rec.approver, [rec.loan_id],
                [f"{rec.approver} reconciled loan {rec.loan_id} for customer {loan.customer_id}",
                 "investigation records show the two have been in contact"],
                "there may be a conflict of interest or collusion. Review the relationship and every loan the approver closed for this customer."))

    # A4 approver pattern
    by_approver = defaultdict(list)
    for rec in unmatched:
        by_approver[rec.approver].append(rec)
    for approver, items in by_approver.items():
        if len(items) >= config.pattern_min:
            total = sum(r.amount for r in items)
            flags.append(AuditFlag("A4", "Approver pattern", approver, [r.loan_id for r in items],
                [f"{approver} marked {len(items)} loans as paid with no matching payment",
                 f"together they total {total:,.0f}"],
                "this is a pattern, not a one-off error. Review all of this approver's reconciliations."))

    # A5 repeat pairing (manual reconciliations of one customer's loans by one approver)
    pairs = Counter()
    pair_loans = defaultdict(list)
    for rec in recs:
        loan = loans.get(rec.loan_id)
        if loan and rec.method == "manual":
            pairs[(rec.approver, loan.customer_id)] += 1
            pair_loans[(rec.approver, loan.customer_id)].append(rec.loan_id)
    for (approver, cust), count in pairs.items():
        if count >= 2:
            flags.append(AuditFlag("A5", "Repeat pairing", approver, pair_loans[(approver, cust)],
                [f"{approver} manually reconciled {count} loans for customer {cust}",
                 "manual reconciliations are normally spread across staff"],
                "the approver and customer may be working together. Check how these loans were assigned."))

    # A7 re-borrowing after an unmatched reconciliation
    loans_by_customer = defaultdict(list)
    for loan in loans.values():
        loans_by_customer[loan.customer_id].append(loan)
    for rec in unmatched:
        loan = loans.get(rec.loan_id)
        if not loan:
            continue
        later = [l for l in loans_by_customer[loan.customer_id]
                 if rec.marked_at < l.disbursed_at <= rec.marked_at + timedelta(days=config.reborrow_days)]
        if later:
            nxt = min(later, key=lambda l: l.disbursed_at)
            flags.append(AuditFlag("A7", "Re-borrowing", rec.approver, [rec.loan_id, nxt.loan_id],
                [f"loan {rec.loan_id} was marked paid with no matching payment on {rec.marked_at:%Y-%m-%d}",
                 f"customer {loan.customer_id} received new loan {nxt.loan_id} for {nxt.amount:,.0f} on {nxt.disbursed_at:%Y-%m-%d}"],
                "the false repayment may have unlocked new credit. Hold further lending to this customer until the repayment is confirmed."))

    for f in flags:
        summary[f.approver]["flags"] += 1
    return flags, dict(summary)


def approver_scores(flags: list[AuditFlag]) -> dict[str, int]:
    scores: dict[str, int] = defaultdict(int)
    for f in flags:
        scores[f.approver] += f.weight
    return {a: min(s, 100) for a, s in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))}


def to_markdown(flags: list[AuditFlag], summary: dict[str, dict]) -> str:
    scores = approver_scores(flags)
    band = lambda v: "high" if v >= 50 else "medium" if v >= 25 else "low"
    lines = [
        "# Reconciliation audit report",
        "",
        f"{sum(s['reconciliations'] for s in summary.values())} reconciliations by {len(summary)} approvers checked against the payment records.",
        "",
        "> A flag is a question, not a finding. Payments can arrive late, under another reference or through another channel. "
        "Give each approver the chance to explain, and follow your organisation's HR, legal and data protection rules.",
        "",
        "## Approvers",
        "",
        "| Approver | Risk | Score | Reconciliations | Manual | No matching payment | Rules |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for approver in sorted(summary, key=lambda a: (-scores.get(a, 0), a)):
        s = summary[approver]
        sc = scores.get(approver, 0)
        rules = sorted({f.rule_id for f in flags if f.approver == approver})
        lines.append(f"| {approver} | {band(sc) if sc else '-'} | {sc} | {s['reconciliations']} | {s['manual']} | {s['unmatched']} | {', '.join(rules) or '-'} |")
    lines += ["", "## Reasoning", ""]
    for f in sorted(flags, key=lambda f: (-scores.get(f.approver, 0), f.approver, -f.weight, f.loan_ids)):
        lines.append(f"- **{f.rule_id} {f.title}** ({f.approver}; {', '.join(f.loan_ids)}). {f.explain()}")
    lines += ["", "## Control recommendations", "",
              "- Require a second approver for every manual reconciliation.",
              "- Allow a loan to be marked paid only against a payment reference that exists in the bank or gateway records.",
              "- Separate duties: staff who collect from customers should not reconcile those customers' loans.",
              "- Review manual reconciliations weekly, by approver.",
              "- Hold new lending to a customer until a manual repayment is confirmed by the bank."]
    return "\n".join(lines) + "\n"
