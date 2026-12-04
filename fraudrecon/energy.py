"""Energy fraud checks for meter readings and small-scale generation.

Energy fraud ranges from tampering with a meter to cut bills, to inflating
solar generation to claim more export or generation payments, to moving or
reselling stolen equipment. This module checks meter registers and readings
against physical facts and explains every flag:

E1  Reading went backwards: a cumulative meter reading fell without a
    recorded meter exchange.
E2  Meter stopped: an import meter showed the same reading for months.
E3  Consumption collapse: a site's daily use fell far below its own history
    and stayed there, a common sign of a bypass.
E4  Readings look made up: most customer-submitted readings end in 0 or 5.
E5  Generation above capacity: more energy than the installed system could
    physically produce in the period.
E6  Export exceeds generation: a site exported more than it generated.
E7  Generation before installation: output recorded before the system was
    installed.
E8  Equipment at two sites: the same panel, inverter, battery or meter
    serial number registered at more than one site.

A flag is a question for a person to answer, not a finding of fraud.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from statistics import median

WEIGHTS = {"E1": 40, "E2": 30, "E3": 35, "E4": 20, "E5": 40, "E6": 40, "E7": 35, "E8": 40}
KINDS = {"import", "export", "generation"}


@dataclass
class Meter:
    meter_id: str
    site_id: str
    kind: str
    serial: str
    installed: date | None
    capacity_kw: float | None


@dataclass
class Reading:
    meter_id: str
    when: date
    value: float
    raw: str
    source: str
    replaced: bool


@dataclass
class EnergyFlag:
    rule_id: str
    title: str
    site_id: str
    premises: list[str]
    conclusion: str

    @property
    def weight(self) -> int:
        return WEIGHTS[self.rule_id]

    def explain(self) -> str:
        return f"Because {'; and '.join(self.premises)}, {self.conclusion}"

    def to_dict(self) -> dict:
        return {"rule_id": self.rule_id, "title": self.title, "site_id": self.site_id,
                "weight": self.weight, "explanation": self.explain()}


@dataclass
class EnergyConfig:
    max_capacity_factor: float = 0.25   # generous for UK solar; peak months are nearer 0.15-0.2
    stopped_days: int = 60
    drop_ratio: float = 0.3
    round_share: float = 0.75
    min_customer_reads: int = 4


def _date(value: str) -> date | None:
    raw = (value or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unreadable date '{value}'. Use YYYY-MM-DD.")


def load_meters(path: str | Path) -> dict[str, Meter]:
    meters = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = {"meter_id", "site_id", "kind"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"'{path}' is missing column(s): {', '.join(sorted(missing))}.")
        for line, row in enumerate(reader, start=2):
            kind = row["kind"].strip().lower()
            if kind not in KINDS:
                raise ValueError(f"{path}, line {line}: kind must be import, export or generation, not '{row['kind']}'.")
            cap = (row.get("capacity_kw") or "").strip()
            meters[row["meter_id"].strip()] = Meter(
                row["meter_id"].strip(), row["site_id"].strip(), kind, (row.get("serial") or "").strip(),
                _date(row.get("installed_date", "")), float(cap) if cap else None)
    return meters


def load_readings(path: str | Path) -> list[Reading]:
    readings = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = {"meter_id", "read_date", "reading"} - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"'{path}' is missing column(s): {', '.join(sorted(missing))}.")
        for line, row in enumerate(reader, start=2):
            try:
                readings.append(Reading(
                    row["meter_id"].strip(), _date(row["read_date"]), float(row["reading"]), row["reading"].strip(),
                    (row.get("source") or "").strip().lower(),
                    (row.get("replaced") or "").strip().lower() in {"yes", "y", "true", "1"}))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{path}, line {line}: {exc}") from exc
    return readings


def load_equipment(path: str | Path) -> list[tuple[str, str, str]]:
    """(serial, kind, site_id)"""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or not {"serial", "site_id"} <= set(reader.fieldnames):
            raise ValueError(f"'{path}' needs serial and site_id columns.")
        return [(r["serial"].strip(), (r.get("kind") or "equipment").strip(), r["site_id"].strip()) for r in reader]


def _periods(reads: list[Reading]):
    """Consecutive pairs since the last meter exchange: (earlier, later, days, delta)."""
    for a, b in zip(reads, reads[1:]):
        if b.replaced:
            continue
        days = (b.when - a.when).days
        if days > 0:
            yield a, b, days, b.value - a.value


def analyse(meters: dict[str, Meter], readings: list[Reading], equipment: list | None = None,
            config: EnergyConfig | None = None) -> tuple[list[EnergyFlag], list[str]]:
    config = config or EnergyConfig()
    flags: list[EnergyFlag] = []
    notes: list[str] = []
    by_meter: dict[str, list[Reading]] = defaultdict(list)
    for r in readings:
        if r.meter_id not in meters:
            notes.append(f"Reading for unknown meter {r.meter_id} on {r.when} was ignored.")
            continue
        by_meter[r.meter_id].append(r)
    for reads in by_meter.values():
        reads.sort(key=lambda r: r.when)

    for meter_id, reads in by_meter.items():
        m = meters[meter_id]
        label = f"{m.kind} meter {meter_id}"

        # E1 backwards
        for a, b, days, delta in _periods(reads):
            if delta < 0:
                flags.append(EnergyFlag("E1", "Reading went backwards", m.site_id,
                    [f"the {label} read {a.raw} on {a.when} and {b.raw} on {b.when}",
                     "a cumulative reading cannot fall, and no meter exchange is recorded"],
                    "the meter may have been wound back or tampered with. Inspect the meter and its seals."))

        if m.kind == "import":
            # E2 stopped
            def qualifies(r):
                return len(r) >= 3 and (r[-1].when - r[0].when).days >= config.stopped_days

            best, run = None, reads[:1]
            for cur in reads[1:]:
                if cur.value == run[-1].value and not cur.replaced:
                    run.append(cur)
                    continue
                if qualifies(run) and (best is None or len(run) > len(best)):
                    best = run
                run = [cur]
            if qualifies(run) and (best is None or len(run) > len(best)):
                best = run
            if best:
                run = best
                flags.append(EnergyFlag("E2", "Meter stopped", m.site_id,
                    [f"the {label} showed {run[0].raw} on {len(run)} readings from {run[0].when} to {run[-1].when}",
                     f"that is {(run[-1].when - run[0].when).days} days with no recorded use"],
                    "the meter may be bypassed or faulty, unless the property was empty. Check occupancy and inspect the meter."))

            # E3 collapse (skipped when the meter has stopped outright: E2 covers that)
            stopped = any(f.rule_id == "E2" and meter_id in f.premises[0] for f in flags)
            daily = [(b.when, delta / days) for a, b, days, delta in _periods(reads) if delta >= 0]
            if len(daily) >= 4 and not stopped:
                baseline = median(d for _, d in daily[:-2])
                recent = [d for _, d in daily[-2:]]
                if baseline > 0 and max(recent) < baseline * config.drop_ratio:
                    flags.append(EnergyFlag("E3", "Consumption collapse", m.site_id,
                        [f"the {label} used a median of {baseline:.1f} kWh a day before",
                         f"in the last two periods it used {recent[0]:.1f} and {recent[1]:.1f} kWh a day, below {config.drop_ratio:.0%} of that"],
                        "the supply may be bypassing the meter, unless use genuinely changed. Check for a change of occupant and inspect the meter."))

        # E4 made-up readings
        customer = [r for r in reads if r.source == "customer"]
        if len(customer) >= config.min_customer_reads:
            rounded = [r for r in customer if r.raw.split(".")[0][-1:] in {"0", "5"}]
            share = len(rounded) / len(customer)
            if share >= config.round_share:
                flags.append(EnergyFlag("E4", "Readings look made up", m.site_id,
                    [f"{len(rounded)} of {len(customer)} customer readings for the {label} end in 0 or 5",
                     "genuine readings end in each digit about equally often"],
                    "the readings may be estimates typed in rather than read from the meter. Ask for a photo of the meter or arrange a visit."))

        if m.kind == "generation":
            # E5 above capacity: one flag per meter, naming the worst period
            if m.capacity_kw:
                over = []
                for a, b, days, delta in _periods(reads):
                    ceiling = m.capacity_kw * 24 * days * config.max_capacity_factor
                    if delta > ceiling:
                        over.append((delta / ceiling, a, b, days, delta, ceiling))
                if over:
                    ratio, a, b, days, delta, ceiling = max(over, key=lambda x: x[0])
                    flags.append(EnergyFlag("E5", "Generation above capacity", m.site_id,
                        [f"the {label} recorded more than a {m.capacity_kw:g} kW system could produce in {len(over)} of {len(reads) - 1} periods",
                         f"at worst, {delta:,.0f} kWh from {a.when} to {b.when}, against a ceiling of about {ceiling:,.0f} kWh even at a {config.max_capacity_factor:.0%} capacity factor ({ratio:.1f} times the ceiling)"],
                        "generation may be overstated to increase payments. Check the meter and the installed capacity."))
            else:
                notes.append(f"Generation meter {meter_id} has no capacity_kw, so E5 was not checked.")
            # E7 before installation
            if m.installed:
                early = [r for r in reads if r.when < m.installed and r.value > 0]
                if early:
                    flags.append(EnergyFlag("E7", "Generation before installation", m.site_id,
                        [f"the {label} is recorded as installed on {m.installed}",
                         f"it shows readings above zero from {early[0].when}, before that date"],
                        "the installation date or the readings are wrong, and payments may have started early. Check the installation certificate."))

    # E6 export > generation, compared on dates both meters were read
    site_meters: dict[str, dict[str, str]] = defaultdict(dict)
    for m in meters.values():
        site_meters[m.site_id].setdefault(m.kind, m.meter_id)
    for site, kinds in site_meters.items():
        if "export" not in kinds or "generation" not in kinds:
            continue
        exp = {r.when: r for r in by_meter.get(kinds["export"], [])}
        gen = {r.when: r for r in by_meter.get(kinds["generation"], [])}
        common = sorted(set(exp) & set(gen))
        if len(common) < 2:
            continue
        exp_total = exp[common[-1]].value - exp[common[0]].value
        gen_total = gen[common[-1]].value - gen[common[0]].value
        if gen_total >= 0 and exp_total > gen_total * 1.02 + 1:
            flags.append(EnergyFlag("E6", "Export exceeds generation", site,
                [f"from {common[0]} to {common[-1]} the site exported {exp_total:,.0f} kWh",
                 f"it generated only {gen_total:,.0f} kWh in the same period"],
                "a site cannot export more than it generates, so one of the meters or the readings is wrong. Check both meters."))

    # E8 equipment at two sites
    serial_sites: dict[str, set[str]] = defaultdict(set)
    serial_kind: dict[str, str] = {}
    for m in meters.values():
        if m.serial:
            serial_sites[m.serial].add(m.site_id)
            serial_kind[m.serial] = "meter"
    for serial, kind, site in equipment or []:
        if serial:
            serial_sites[serial].add(site)
            serial_kind.setdefault(serial, kind)
    for serial, sites in sorted(serial_sites.items()):
        if len(sites) > 1:
            for site in sorted(sites):
                flags.append(EnergyFlag("E8", "Equipment at two sites", site,
                    [f"{serial_kind[serial]} serial {serial} is registered at {', '.join(sorted(sites))}",
                     "one physical item can only be installed in one place"],
                    "the item may be claimed twice, or moved or resold after theft. Check the serial number on site."))

    return flags, notes


def site_scores(meters: dict[str, Meter], flags: list[EnergyFlag]) -> dict[str, int]:
    scores = {m.site_id: 0 for m in meters.values()}
    for f in flags:
        scores[f.site_id] = min(100, scores.get(f.site_id, 0) + f.weight)
    return dict(sorted(scores.items(), key=lambda kv: (-kv[1], kv[0])))


def to_markdown(meters: dict[str, Meter], flags: list[EnergyFlag], notes: list[str]) -> str:
    scores = site_scores(meters, flags)
    flagged = [s for s, v in scores.items() if v > 0]
    band = lambda v: "high" if v >= 50 else "medium" if v >= 25 else "low"
    lines = [
        "# Energy fraud check report",
        "",
        f"{len(scores)} sites checked, {len(flagged)} flagged for review.",
        "",
        "> Flags are questions for a person to answer, not findings of fraud. Many have innocent explanations, such as an empty property or a faulty meter.",
        "",
        "## Sites needing review",
        "",
        "| Site | Risk | Score | Rules |",
        "| --- | --- | --- | --- |",
    ]
    for s in flagged:
        rules = sorted({f.rule_id for f in flags if f.site_id == s})
        lines.append(f"| {s} | {band(scores[s])} | {scores[s]} | {', '.join(rules)} |")
    lines += ["", "## Reasoning", ""]
    for f in sorted(flags, key=lambda f: (-f.weight, f.site_id)):
        lines.append(f"- **{f.rule_id} {f.title}** ({f.site_id}). {f.explain()}")
    if notes:
        lines += ["", "## Notes", ""] + [f"- {x}" for x in notes]
    return "\n".join(lines) + "\n"
