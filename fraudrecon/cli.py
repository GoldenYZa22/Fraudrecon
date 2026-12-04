"""Command-line entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .engine import load_config, load_records, reconcile, unmatched_reference
from .report import to_json, to_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fraudrecon",
        description=(
            "Reconcile declared information against reference records, explain every "
            "discrepancy, and link cases that share details. "
            "Run 'fraudrecon timeline --help' for insider-fraud timelines, 'fraudrecon planting --help' for tree-planting claims, 'fraudrecon energy --help' for meter and generation checks, 'fraudrecon payments --help' for reconciliation audits, or 'fraudrecon insider --help' for the insider-risk view."
        ),
    )
    parser.add_argument("declared", help="CSV of declared or field-collected records")
    parser.add_argument("reference", help="CSV of reference (system of record) data")
    parser.add_argument("-c", "--config", required=True, help="JSON field configuration")
    parser.add_argument("-o", "--out", help="Write the Markdown report here (default: print)")
    parser.add_argument("--json", dest="json_out", help="Also write a JSON report here")
    parser.add_argument("--no-mask", action="store_true", help="Show personal data in reports")
    parser.add_argument("--fail-on", choices=["medium", "high"], help="Exit with code 2 if any case reaches this band")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def build_timeline_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fraudrecon timeline",
        description=(
            "Merge activity logs, transactions and call records into one timeline and "
            "flag patterns that suggest insider involvement, with the reasoning for each."
        ),
    )
    parser.add_argument("events", nargs="+", help="Event CSVs (timestamp, agent, account, action[, source, counterparty, details])")
    parser.add_argument("-a", "--assignments", help="CSV of account, agent[, phone]: who owns each account")
    parser.add_argument("-i", "--incidents", help="CSV with an 'account' column of confirmed fraud cases")
    parser.add_argument("-w", "--window", type=int, default=15, help="Minutes between a call and an action to link them (default 15)")
    parser.add_argument("--hours", default="08:00-18:00", help="Working hours (default 08:00-18:00)")
    parser.add_argument("--weekends", action="store_true", help="Treat weekends as working days")
    parser.add_argument("--offset", action="append", default=[], metavar="SOURCE=SECONDS",
                        help="Correct clock drift, e.g. calls=+120 adds two minutes to every call record")
    parser.add_argument("-o", "--out", help="Write the Markdown report here (default: print)")
    parser.add_argument("--json", dest="json_out", help="Also write a JSON report here")
    parser.add_argument("--no-mask", action="store_true", help="Show phone numbers in reports")
    return parser


def timeline_main(argv: list[str]) -> int:
    import json

    from . import timeline as tl

    args = build_timeline_parser().parse_args(argv)
    try:
        start, end = tl.parse_hours(args.hours)
        offsets = dict(tl.parse_offset(o) for o in args.offset)
        config = tl.TimelineConfig(window_minutes=args.window, work_start=start, work_end=end,
                                   weekends_off=not args.weekends, offsets=offsets)
        events = [e for path in args.events for e in tl.load_events(path, offsets)]
        assignments = tl.load_assignments(args.assignments) if args.assignments else {}
        incidents = tl.load_incidents(args.incidents) if args.incidents else set()
    except (OSError, ValueError) as exc:
        print(f"fraudrecon timeline: {exc}", file=sys.stderr)
        return 1

    flags = tl.analyse(events, assignments, incidents, config)
    markdown = tl.to_markdown(events, flags, config, incidents, masked=not args.no_mask)
    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    if args.json_out:
        payload = {"agents": tl.agent_scores(flags), "flags": [f.to_dict() for f in flags]}
        if not args.no_mask:
            from .report import mask
            for f in payload["flags"]:
                for e in f["events"]:
                    e["counterparty"] = mask(e["counterparty"], "phone")
        Path(args.json_out).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 0


def build_planting_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fraudrecon planting",
        description="Check tree-planting claims for double counting, reused photos, typed coordinates and other warning signs.",
    )
    parser.add_argument("claims", help="CSV of planting claims")
    parser.add_argument("-s", "--sites", help="CSV of site_id, coordinates, radius_km")
    parser.add_argument("-p", "--photos", help="Folder holding the claim photos")
    parser.add_argument("--duplicate-metres", type=float, default=3.0, help="Trees closer than this are flagged (default 3)")
    parser.add_argument("--max-per-hour", type=int, default=40, help="Most trees one recorder can log in an hour (default 40)")
    parser.add_argument("-o", "--out", help="Write the Markdown report here (default: print)")
    parser.add_argument("--json", dest="json_out", help="Also write a JSON report here")
    parser.add_argument("--no-mask", action="store_true", help="Show exact coordinates (rounded to about 1 km by default)")
    return parser


def planting_main(argv: list[str]) -> int:
    import json

    from . import planting as pl

    args = build_planting_parser().parse_args(argv)
    try:
        claims = pl.load_claims(args.claims)
        sites = pl.load_sites(args.sites) if args.sites else {}
    except (OSError, ValueError) as exc:
        print(f"fraudrecon planting: {exc}", file=sys.stderr)
        return 1
    config = pl.PlantingConfig(duplicate_metres=args.duplicate_metres, max_trees_per_hour=args.max_per_hour)
    flags, notes = pl.analyse(claims, sites, args.photos, config)
    markdown = pl.to_markdown(claims, flags, notes, masked=not args.no_mask)
    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    if args.json_out:
        payload = {"scores": pl.claim_scores(claims, flags), "flags": [f.to_dict() for f in flags], "notes": notes}
        Path(args.json_out).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 0


def build_energy_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fraudrecon energy",
        description="Check meter readings and small-scale generation for tampering, made-up readings, inflated generation and equipment reuse.",
    )
    parser.add_argument("meters", help="CSV of meter_id, site_id, kind (import/export/generation), serial, installed_date, capacity_kw")
    parser.add_argument("readings", help="CSV of meter_id, read_date, reading (cumulative kWh), source, replaced")
    parser.add_argument("-e", "--equipment", help="CSV of serial, kind, site_id for panels, inverters and batteries")
    parser.add_argument("--capacity-factor", type=float, default=0.25, help="Highest believable capacity factor (default 0.25)")
    parser.add_argument("-o", "--out", help="Write the Markdown report here (default: print)")
    parser.add_argument("--json", dest="json_out", help="Also write a JSON report here")
    return parser


def energy_main(argv: list[str]) -> int:
    import json

    from . import energy as en

    args = build_energy_parser().parse_args(argv)
    try:
        meters = en.load_meters(args.meters)
        readings = en.load_readings(args.readings)
        equipment = en.load_equipment(args.equipment) if args.equipment else []
    except (OSError, ValueError) as exc:
        print(f"fraudrecon energy: {exc}", file=sys.stderr)
        return 1
    flags, notes = en.analyse(meters, readings, equipment, en.EnergyConfig(max_capacity_factor=args.capacity_factor))
    markdown = en.to_markdown(meters, flags, notes)
    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    if args.json_out:
        payload = {"scores": en.site_scores(meters, flags), "flags": [f.to_dict() for f in flags], "notes": notes}
        Path(args.json_out).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 0


def build_payments_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fraudrecon payments",
        description="Audit loan reconciliations: who marked each loan as paid, and did the money arrive?",
    )
    parser.add_argument("loans", help="CSV of loan_id, customer_id, amount, disbursed_at")
    parser.add_argument("reconciliations", help="CSV of rec_id, loan_id, marked_at, amount, approver, method (auto/manual), reference, second_approver")
    parser.add_argument("payments", help="CSV from the bank or payment gateway: reference, loan_id, amount, received_at")
    parser.add_argument("-l", "--links", help="CSV of approver, customer_id pairs known to be in contact")
    parser.add_argument("--match-days", type=int, default=3, help="Days either side to match a payment by loan (default 3)")
    parser.add_argument("-o", "--out", help="Write the Markdown report here (default: print)")
    parser.add_argument("--json", dest="json_out", help="Also write a JSON report here")
    return parser


def payments_main(argv: list[str]) -> int:
    import json

    from . import payments as pa

    args = build_payments_parser().parse_args(argv)
    try:
        loans = pa.load_loans(args.loans)
        recs = pa.load_reconciliations(args.reconciliations)
        pays = pa.load_payments(args.payments)
        links = pa.load_links(args.links) if args.links else set()
    except (OSError, ValueError) as exc:
        print(f"fraudrecon payments: {exc}", file=sys.stderr)
        return 1
    flags, summary = pa.analyse(loans, recs, pays, links, pa.AuditConfig(match_days=args.match_days))
    markdown = pa.to_markdown(flags, summary)
    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    if args.json_out:
        payload = {"approvers": summary, "scores": pa.approver_scores(flags), "flags": [f.to_dict() for f in flags]}
        Path(args.json_out).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 0


def build_insider_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fraudrecon insider",
        description="Insider-risk view: control gaps in an access register, beside behaviour flags from the timeline and payments checks.",
    )
    parser.add_argument("accounts", help="CSV of account, owners (separated by ;), permissions (;), privileged, vaulted, status, last_login")
    parser.add_argument("staff", help="CSV of staff_id, role, status (active/leaver), left_date")
    parser.add_argument("--timeline", help="JSON report from 'fraudrecon timeline --json'")
    parser.add_argument("--payments", help="JSON report from 'fraudrecon payments --json'")
    parser.add_argument("--dormant-days", type=int, default=90, help="Days unused before a privileged account counts as dormant (default 90)")
    parser.add_argument("-o", "--out", help="Write the Markdown report here (default: print)")
    parser.add_argument("--json", dest="json_out", help="Also write a JSON report here")
    return parser


def insider_main(argv: list[str]) -> int:
    import json

    from . import insider as ins

    args = build_insider_parser().parse_args(argv)
    try:
        accounts = ins.load_accounts(args.accounts)
        staff = ins.load_staff(args.staff)
        behaviour = {}
        for path, kind in ((args.timeline, "timeline"), (args.payments, "payments")):
            if path:
                for who, items in ins.load_behaviour(path, kind).items():
                    behaviour.setdefault(who, []).extend(items)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"fraudrecon insider: {exc}", file=sys.stderr)
        return 1
    gaps, people = ins.analyse(accounts, staff, behaviour, dormant_days=args.dormant_days)
    markdown = ins.to_markdown(gaps, people)
    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    if args.json_out:
        payload = {"gaps": [g.to_dict() for g in gaps],
                   "people": {k: {"gaps": v.gaps, "behaviour": v.behaviour, "behaviour_score": v.behaviour_score} for k, v in people.items()}}
        Path(args.json_out).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "timeline":
        return timeline_main(argv[1:])
    if argv and argv[0] == "planting":
        return planting_main(argv[1:])
    if argv and argv[0] == "energy":
        return energy_main(argv[1:])
    if argv and argv[0] == "payments":
        return payments_main(argv[1:])
    if argv and argv[0] == "insider":
        return insider_main(argv[1:])
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
        declared = load_records(args.declared, config["key"])
        reference = load_records(args.reference, config["key"])
    except (OSError, ValueError) as exc:
        print(f"fraudrecon: {exc}", file=sys.stderr)
        return 1

    results = reconcile(declared, reference, config)
    unmatched = unmatched_reference(declared, reference)
    masked = not args.no_mask

    markdown = to_markdown(results, unmatched, masked)
    if args.out:
        Path(args.out).write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    if args.json_out:
        Path(args.json_out).write_text(to_json(results, unmatched, masked), encoding="utf-8")

    if args.fail_on:
        threshold = {"medium": 25, "high": 50}[args.fail_on]
        if any(r.score >= threshold for r in results):
            return 2
    return 0
