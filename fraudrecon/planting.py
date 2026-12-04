"""Tree-planting claim verification.

Wherever money depends on trees being planted, counted or cared for (grants,
contractor payments, carbon or offset schemes), claims can be inflated. This
module checks a register of planting claims against simple physical and
procedural facts and explains every flag:

P1  Duplicate location: two different trees recorded within a few metres,
    a sign of double counting.
P2  Outside the declared site: the tree is further from its site than the
    site's radius allows.
P3  Reused photo: the same photo file supports more than one claim.
P4  Mirrored or near-identical photo: a photo is a flipped or lightly edited
    copy of another claim's photo (needs the optional Pillow package).
P5  Typed coordinates: too few decimal places to have come from a GPS fix.
P6  Edited after inspection: the record changed after it was inspected.
P7  Impossible dates: planted after it was recorded, or in the future.
P8  Implausible pace: one recorder logging trees faster than is physically
    possible on the ground.

A flag is a question for a person to answer, not a finding of fraud.
"""

from __future__ import annotations

import csv
import hashlib
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

from . import normalize as n

WEIGHTS = {"P1": 35, "P2": 25, "P3": 40, "P4": 40, "P5": 15, "P6": 30, "P7": 30, "P8": 20}


@dataclass
class Claim:
    claim_id: str
    tree_id: str
    site_id: str
    lat: float | None
    lon: float | None
    raw_coords: str
    recorder: str
    planted: date | None
    recorded_at: datetime | None
    inspected_at: datetime | None
    last_edited_at: datetime | None
    photo: str
    species: str = ""


@dataclass
class PlantingFlag:
    rule_id: str
    title: str
    claims: list[str]
    premises: list[str]
    conclusion: str

    @property
    def weight(self) -> int:
        return WEIGHTS[self.rule_id]

    def explain(self) -> str:
        return f"Because {'; and '.join(self.premises)}, {self.conclusion}"

    def to_dict(self) -> dict:
        return {"rule_id": self.rule_id, "title": self.title, "claims": self.claims,
                "weight": self.weight, "explanation": self.explain()}


@dataclass
class PlantingConfig:
    duplicate_metres: float = 3.0
    min_decimals: int = 5
    max_trees_per_hour: int = 40
    today: date = field(default_factory=date.today)


def _dt(value: str | None) -> datetime | None:
    raw = (value or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unreadable date or time '{value}'. Use YYYY-MM-DD HH:MM.")


def _decimals(raw: str) -> int:
    """Fewest decimal places across the two coordinates as written."""
    parts = [p.strip() for p in raw.split(",")]
    counts = [len(p.split(".")[1]) if "." in p else 0 for p in parts if p]
    return min(counts) if counts else 0


def load_claims(path: str | Path) -> list[Claim]:
    required = {"claim_id", "tree_id", "site_id", "coordinates", "recorder", "planted_date", "recorded_at"}
    claims = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"'{path}' is missing column(s): {', '.join(sorted(missing))}.")
        for line, row in enumerate(reader, start=2):
            try:
                coords = n.coordinates(row["coordinates"])
                planted = _dt(row["planted_date"])
                claims.append(Claim(
                    claim_id=row["claim_id"].strip(),
                    tree_id=row["tree_id"].strip(),
                    site_id=row["site_id"].strip(),
                    lat=coords[0] if coords else None,
                    lon=coords[1] if coords else None,
                    raw_coords=row["coordinates"].strip(),
                    recorder=row["recorder"].strip(),
                    planted=planted.date() if planted else None,
                    recorded_at=_dt(row["recorded_at"]),
                    inspected_at=_dt(row.get("inspected_at")),
                    last_edited_at=_dt(row.get("last_edited_at")),
                    photo=(row.get("photo") or "").strip(),
                    species=(row.get("species") or "").strip(),
                ))
            except ValueError as exc:
                raise ValueError(f"{path}, line {line}: {exc}") from exc
    return claims


def load_sites(path: str | Path) -> dict[str, tuple[float, float, float]]:
    """site_id -> (lat, lon, radius_km)"""
    sites = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames or not {"site_id", "coordinates", "radius_km"} <= set(reader.fieldnames):
            raise ValueError(f"'{path}' needs site_id, coordinates and radius_km columns.")
        for row in reader:
            c = n.coordinates(row["coordinates"])
            if c is None:
                raise ValueError(f"Unreadable coordinates for site {row['site_id']}.")
            sites[row["site_id"].strip()] = (c[0], c[1], float(row["radius_km"]))
    return sites


# ---- photo fingerprints ----------------------------------------------------

def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dhash(img, size: int = 8) -> int:
    gray = img.convert("L").resize((size + 1, size))
    px = list(gray.getdata())
    bits = 0
    for row in range(size):
        for col in range(size):
            left, right = px[row * (size + 1) + col], px[row * (size + 1) + col + 1]
            bits = (bits << 1) | (left > right)
    return bits


def photo_fingerprints(path: Path) -> tuple[int, int] | None:
    """(dhash, dhash of the mirror image), or None if Pillow is not installed."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return None
    with Image.open(path) as img:
        return _dhash(img), _dhash(ImageOps.mirror(img))


def _hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


# ---- analysis ----------------------------------------------------------------

def analyse(claims: list[Claim], sites: dict | None = None, photo_dir: str | Path | None = None,
            config: PlantingConfig | None = None) -> tuple[list[PlantingFlag], list[str]]:
    """Returns (flags, notes). Notes say what could not be checked."""
    config = config or PlantingConfig()
    sites = sites or {}
    flags: list[PlantingFlag] = []
    notes: list[str] = []

    # P1 duplicate locations (pairs of different trees)
    located = [c for c in claims if c.lat is not None]
    for i, a in enumerate(located):
        for b in located[i + 1:]:
            if a.tree_id == b.tree_id:
                continue
            metres = n.distance_km((a.lat, a.lon), (b.lat, b.lon)) * 1000
            if metres <= config.duplicate_metres:
                flags.append(PlantingFlag(
                    "P1", "Duplicate location", [a.claim_id, b.claim_id],
                    [f"trees {a.tree_id} and {b.tree_id} are recorded {metres:.1f} m apart",
                     f"that is within {config.duplicate_metres:g} m, closer than trees are normally planted"],
                    "the same tree may have been counted twice. Visit the location or compare the photos."))

    # P2 outside declared site
    for c in located:
        site = sites.get(c.site_id)
        if site is None:
            continue
        km = n.distance_km((c.lat, c.lon), (site[0], site[1]))
        if km > site[2]:
            flags.append(PlantingFlag(
                "P2", "Outside the declared site", [c.claim_id],
                [f"tree {c.tree_id} is declared at site {c.site_id}",
                 f"its coordinates are {km:.2f} km from the site centre, beyond the site's {site[2]:g} km radius"],
                "the tree may not be where the claim says. Check the site boundary and the recorded position."))

    # P3 and P4 photos
    if photo_dir:
        base = Path(photo_dir)
        by_hash: dict[str, list[Claim]] = defaultdict(list)
        prints: dict[str, tuple[int, int]] = {}
        pillow_missing = False
        for c in claims:
            if not c.photo:
                continue
            path = base / Path(c.photo).name
            if not path.is_file():
                notes.append(f"Photo for claim {c.claim_id} not found: {c.photo}")
                continue
            by_hash[file_hash(path)].append(c)
            fp = photo_fingerprints(path)
            if fp is None:
                pillow_missing = True
            else:
                prints[c.claim_id] = fp
        exact_pairs = set()
        for group in by_hash.values():
            if len(group) > 1:
                ids = [c.claim_id for c in group]
                exact_pairs.update((a, b) for a in ids for b in ids if a < b)
                flags.append(PlantingFlag(
                    "P3", "Reused photo", ids,
                    [f"the same photo file supports {len(ids)} claims ({', '.join(ids)})",
                     f"those claims are for different trees ({', '.join(sorted({c.tree_id for c in group}))})"],
                    "one planting may be supporting several claims. Ask for an original photo of each tree."))
        if pillow_missing:
            notes.append("Mirrored and edited photos were not checked: install Pillow (pip install pillow) to enable P4.")
        ids = sorted(prints)
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                if (a, b) in exact_pairs:
                    continue
                ha, ma = prints[a]
                hb, _ = prints[b]
                if _hamming(ma, hb) <= 6:
                    kind = "a mirror image of"
                elif _hamming(ha, hb) <= 6:
                    kind = "almost identical to"
                else:
                    continue
                flags.append(PlantingFlag(
                    "P4", "Mirrored or edited photo", [a, b],
                    [f"the photo for claim {b} is {kind} the photo for claim {a}",
                     "the files are not identical, so the copy was flipped, cropped or re-saved"],
                    "a photo may have been altered to pass as a different tree. Compare them side by side."))
    else:
        notes.append("Photos were not checked: pass --photos with the folder that holds them.")

    # P5 typed coordinates
    for c in claims:
        if c.raw_coords and c.lat is not None and _decimals(c.raw_coords) < config.min_decimals:
            flags.append(PlantingFlag(
                "P5", "Coordinates look typed", [c.claim_id],
                [f"the coordinates for tree {c.tree_id} have only {_decimals(c.raw_coords)} decimal places",
                 f"a GPS fix usually gives {config.min_decimals} or more"],
                "the position may have been typed in rather than recorded on site. Ask how it was captured."))

    # P6 edited after inspection
    for c in claims:
        if c.inspected_at and c.last_edited_at and c.last_edited_at > c.inspected_at:
            flags.append(PlantingFlag(
                "P6", "Edited after inspection", [c.claim_id],
                [f"the record for tree {c.tree_id} was inspected at {c.inspected_at:%Y-%m-%d %H:%M}",
                 f"it was edited afterwards, at {c.last_edited_at:%Y-%m-%d %H:%M}"],
                "the inspected version may no longer be what is claimed. Compare it with the change history."))

    # P7 impossible dates
    for c in claims:
        reasons = []
        if c.planted and c.planted > config.today:
            reasons.append(f"the planting date {c.planted} is in the future")
        if c.planted and c.recorded_at and c.planted > c.recorded_at.date():
            reasons.append(f"the tree was recorded on {c.recorded_at:%Y-%m-%d}, before its planting date {c.planted}")
        if reasons:
            flags.append(PlantingFlag("P7", "Impossible dates", [c.claim_id], reasons,
                                      "the record cannot be right as it stands. Ask for the field notes."))

    # P8 implausible pace per recorder
    by_recorder: dict[str, list[Claim]] = defaultdict(list)
    for c in claims:
        if c.recorder and c.recorded_at:
            by_recorder[c.recorder].append(c)
    for recorder, items in by_recorder.items():
        items.sort(key=lambda c: c.recorded_at)
        start = 0
        worst = None
        for end in range(len(items)):
            while items[end].recorded_at - items[start].recorded_at > timedelta(hours=1):
                start += 1
            window = items[start:end + 1]
            if len(window) > config.max_trees_per_hour and (worst is None or len(window) > len(worst)):
                worst = list(window)
        if worst:
            flags.append(PlantingFlag(
                "P8", "Implausible pace", [c.claim_id for c in worst],
                [f"recorder {recorder} logged {len(worst)} trees within one hour, from {worst[0].recorded_at:%H:%M} to {worst[-1].recorded_at:%H:%M} on {worst[0].recorded_at:%Y-%m-%d}",
                 f"that is faster than the {config.max_trees_per_hour} per hour that fieldwork allows"],
                "records may have been entered in bulk rather than in the field. Check against site visit logs."))

    return flags, notes


def claim_scores(claims: list[Claim], flags: list[PlantingFlag]) -> dict[str, int]:
    scores = {c.claim_id: 0 for c in claims}
    for f in flags:
        for cid in f.claims:
            scores[cid] = min(100, scores.get(cid, 0) + f.weight)
    return dict(sorted(scores.items(), key=lambda kv: (-kv[1], kv[0])))


def _band(score: int) -> str:
    return "high" if score >= 50 else "medium" if score >= 25 else "low"


def _short(ids: list[str]) -> str:
    return ", ".join(ids) if len(ids) <= 6 else f"{ids[0]} to {ids[-1]}, {len(ids)} claims"


def to_markdown(claims: list[Claim], flags: list[PlantingFlag], notes: list[str], masked: bool = True) -> str:
    scores = claim_scores(claims, flags)
    by_id = {c.claim_id: c for c in claims}
    pace_only = {cid for f in flags if f.rule_id == "P8" for cid in f.claims
                 if {g.rule_id for g in flags if cid in g.claims} == {"P8"}}
    flagged = [c for c, s in scores.items() if s > 0 and c not in pace_only]
    total_flagged = sum(1 for s in scores.values() if s > 0)
    lines = [
        "# Planting claim verification report",
        "",
        f"{len(claims)} claims checked, {total_flagged} flagged for review."
        + (" Coordinates are rounded to about 1 km; run with --no-mask to show them in full." if masked else ""),
        "",
        "> Flags are questions for a person to answer, not findings of fraud. Each one lists the facts behind it.",
        "",
        "## Claims needing review",
        "",
        "| Claim | Tree | Site | Approx. location | Risk | Score | Rules |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for cid in flagged:
        c = by_id[cid]
        loc = "-" if c.lat is None else (f"{c.lat:.2f}, {c.lon:.2f}" if masked else c.raw_coords)
        rules = sorted({f.rule_id for f in flags if cid in f.claims})
        lines.append(f"| {cid} | {c.tree_id} | {c.site_id} | {loc} | {_band(scores[cid])} | {scores[cid]} | {', '.join(rules)} |")
    pace = [f for f in flags if f.rule_id == "P8"]
    if pace:
        lines += ["", "## Recorders entering trees implausibly fast", "",
                  "These claims are flagged only for the pace at which they were entered, so they are listed here as one finding per recorder.", ""]
        for f in pace:
            lines.append(f"- {_short(f.claims)}")
    lines += ["", "## Reasoning", ""]
    for f in sorted(flags, key=lambda f: (-f.weight, f.claims)):
        explanation = f.explain()
        if len(f.claims) > 6:
            explanation = explanation.replace(f"({', '.join(f.claims)})", f"({_short(f.claims)})")
        lines.append(f"- **{f.rule_id} {f.title}** ({_short(f.claims)}). {explanation}")
    if notes:
        lines += ["", "## Not checked", ""] + [f"- {note}" for note in notes]
    return "\n".join(lines) + "\n"
