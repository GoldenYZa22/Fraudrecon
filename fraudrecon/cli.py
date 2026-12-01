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
            "discrepancy, and link cases that share details."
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


def main(argv: list[str] | None = None) -> int:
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
