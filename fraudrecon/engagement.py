"""Engagement rings: staged comments that make a scam page look genuine.

Scam pages and new accounts are often propped up by co-conspirators who fill
the comments with thanks, praise and payout "proof". Each comment looks
ordinary; the group behaviour does not. This check follows published
coordination-detection methods:

- Build a network of accounts linked by shared behaviour: commenting on the
  same posts (Pacheco et al., ICWSM 2021).
- Strengthen links when accounts act on the same posts within minutes of each
  other, in "lockstep" (Beutel et al., CopyCatch, WWW 2013), or with nearly
  the same words (as adapted for TikTok, arXiv 2505.10867).
- Prune weak links and report the dense groups that remain.

C1  Engagement ring: accounts that repeatedly comment on the same posts together.
C2  Lockstep: ring members commenting on the same posts within minutes of each other.
C3  Template comments: ring members posting near-identical wording.
C4  New-account ring: most ring members created recently.
C5  Staged page: a page whose comments come mostly from one ring.

A flag is a question for a person to answer, not a finding of fraud. Fans of
the same creator also comment together; the evidence is in the combination.
"""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from itertools import combinations

WEIGHTS = {"C1": 30, "C2": 25, "C3": 25, "C4": 20, "C5": 40}
TITLES = {"C1": "Engagement ring", "C2": "Lockstep commenting", "C3": "Template comments",
          "C4": "New-account ring", "C5": "Staged page"}
ADVICE = {
    "C1": "Review the group together, and report it to the platform as possible coordinated activity.",
    "C2": "Check the timing pattern; genuine audiences rarely arrive within minutes on post after post.",
    "C3": "Treat repeated testimonials as staged unless the commenters can be verified.",
    "C4": "Treat praise from recently created accounts as unverified.",
    "C5": "Warn customers not to rely on the page's comments, and add it to the watchlist review if scams are reported.",
}


@dataclass
class Comment:
    post_id: str
    page: str
    account: str
    at: datetime
    text: str


@dataclass
class Account:
    account: str
    created: date | None
    posts: int | None
    followers: int | None


@dataclass
class EngagementConfig:
    min_shared_posts: int = 3
    min_overlap: float = 0.5
    lockstep_minutes: int = 30
    text_similarity: float = 0.6
    new_account_days: int = 60
    min_ring_size: int = 3
    staged_share: float = 0.5


@dataclass
class Ring:
    ring_id: str
    members: list[str]
    posts: list[str]
    pages: list[str]
    lockstep_pairs: int
    pair_count: int
    template_pairs: int
    new_members: list[str]


@dataclass
class EngagementFlag:
    rule_id: str
    subject: str
    accounts: list[str]
    premises: list[str]
    conclusion: str

    @property
    def title(self) -> str:
        return TITLES[self.rule_id]

    @property
    def weight(self) -> int:
        return WEIGHTS[self.rule_id]

    def explain(self) -> str:
        return f"Because {'; and '.join(self.premises)}, {self.conclusion}"

    def to_dict(self) -> dict:
        return {"rule_id": self.rule_id, "title": self.title, "subject": self.subject,
                "accounts": self.accounts, "weight": self.weight, "explanation": self.explain()}


def _read(path, required: set[str]) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    missing = required - set(rows[0].keys() if rows else required)
    if missing:
        raise ValueError(f"{path}: missing column(s) {', '.join(sorted(missing))}")
    return rows


def load_comments(path) -> list[Comment]:
    out = []
    for i, r in enumerate(_read(path, {"post_id", "page", "account", "timestamp"})):
        try:
            at = datetime.fromisoformat(r["timestamp"].strip())
        except ValueError:
            raise ValueError(f"{path} line {i + 2}: cannot read date and time '{r['timestamp']}'") from None
        out.append(Comment(r["post_id"].strip(), r["page"].strip(), r["account"].strip(), at, (r.get("text") or "").strip()))
    return out


def load_accounts(path) -> dict[str, Account]:
    out = {}
    for r in _read(path, {"account"}):
        created = (r.get("created") or "").strip()
        posts = (r.get("posts") or "").strip()
        followers = (r.get("followers") or "").strip()
        out[r["account"].strip()] = Account(r["account"].strip(), date.fromisoformat(created) if created else None,
                                            int(posts) if posts else None, int(followers) if followers else None)
    return out


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9']+", text.lower()))


def _similar(a: str, b: str) -> float:
    x, y = _tokens(a), _tokens(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def find_rings(comments: list[Comment], accounts: dict[str, Account] | None = None, today: date | None = None,
               config: EngagementConfig | None = None) -> list[Ring]:
    cfg = config or EngagementConfig()
    accounts = accounts or {}
    today = today or max((c.at.date() for c in comments), default=date.today())
    by_account: dict[str, dict[str, Comment]] = defaultdict(dict)
    for c in sorted(comments, key=lambda c: c.at):
        by_account[c.account].setdefault(c.post_id, c)  # first comment per post
    page_of = {c.post_id: c.page for c in comments}

    # Step 1: link accounts that comment on the same posts (co-engagement network)
    edges: dict[tuple[str, str], dict] = {}
    for a, b in combinations(sorted(by_account), 2):
        shared = set(by_account[a]) & set(by_account[b])
        if len(shared) < cfg.min_shared_posts:
            continue
        overlap = len(shared) / min(len(by_account[a]), len(by_account[b]))
        if overlap < cfg.min_overlap:
            continue
        # Step 2: lockstep timing and similar wording on the shared posts
        lockstep = sum(abs(by_account[a][p].at - by_account[b][p].at) <= timedelta(minutes=cfg.lockstep_minutes) for p in shared)
        template = sum(_similar(by_account[a][p].text, by_account[b][p].text) >= cfg.text_similarity for p in shared)
        # Being on the same posts is not enough (fans and victims do that too):
        # keep a link only if the pair also acts in lockstep or with the same words on most shared posts.
        if max(lockstep, template) * 2 < len(shared):
            continue
        edges[(a, b)] = {"shared": shared, "lockstep": lockstep, "template": template}

    # Step 3: dense groups = connected components of the pruned network
    adjacency = defaultdict(set)
    for a, b in edges:
        adjacency[a].add(b)
        adjacency[b].add(a)
    seen, rings = set(), []
    for start in sorted(adjacency):
        if start in seen:
            continue
        group, stack = set(), [start]
        while stack:
            n = stack.pop()
            if n not in group:
                group.add(n)
                stack.extend(adjacency[n] - group)
        seen |= group
        if len(group) < cfg.min_ring_size:
            continue
        members = sorted(group)
        pair_edges = [edges[p] for p in combinations(members, 2) if p in edges]
        posts = sorted(set().union(*(e["shared"] for e in pair_edges)))
        new = [m for m in members if accounts.get(m) and accounts[m].created
               and (today - accounts[m].created).days <= cfg.new_account_days]
        rings.append(Ring(f"ring-{len(rings) + 1}", members, posts, sorted({page_of[p] for p in posts}),
                          sum(e["lockstep"] for e in pair_edges), len(pair_edges),
                          sum(e["template"] for e in pair_edges), new))
    return rings


def analyse(comments: list[Comment], accounts: dict[str, Account] | None = None, today: date | None = None,
            config: EngagementConfig | None = None) -> tuple[list[Ring], list[EngagementFlag]]:
    cfg = config or EngagementConfig()
    rings = find_rings(comments, accounts, today, cfg)
    flags: list[EngagementFlag] = []
    for ring in rings:
        names = ", ".join(ring.members)
        flags.append(EngagementFlag("C1", ring.ring_id, ring.members,
                                    [f"{len(ring.members)} accounts ({names}) repeatedly comment on the same posts",
                                     f"together they cover {len(ring.posts)} posts on {', '.join(ring.pages)}"],
                                    "they may be acting as a group to make the content look popular."))
        if ring.lockstep_pairs and ring.lockstep_pairs >= ring.pair_count:
            flags.append(EngagementFlag("C2", ring.ring_id, ring.members,
                                        [f"on shared posts, pairs of members commented within {cfg.lockstep_minutes} minutes "
                                         f"of each other {ring.lockstep_pairs} times"],
                                        "the comments may be coordinated rather than organic."))
        texts = [(c.account, c.text) for c in comments if c.account in ring.members and c.text]
        repeated = sum(any(o != a and _similar(t, u) >= cfg.text_similarity for o, u in texts) for a, t in texts)
        if texts and repeated * 2 >= len(texts):
            flags.append(EngagementFlag("C3", ring.ring_id, ring.members,
                                        [f"{repeated} of the ring's {len(texts)} comments closely repeat wording "
                                         "used by another member"],
                                        "the comments may follow a script, such as staged payout testimonials."))
        if len(ring.new_members) * 2 > len(ring.members):
            flags.append(EngagementFlag("C4", ring.ring_id, ring.new_members,
                                        [f"{len(ring.new_members)} of {len(ring.members)} members were created within "
                                         f"the last {cfg.new_account_days} days"],
                                        "the group may have been created for this purpose."))

    # C5: pages whose comments come mostly from one ring
    per_page = defaultdict(list)
    for c in comments:
        per_page[c.page].append(c)
    for page, items in sorted(per_page.items()):
        for ring in rings:
            from_ring = [c for c in items if c.account in ring.members]
            share = len(from_ring) / len(items)
            if share >= cfg.staged_share:
                flags.append(EngagementFlag("C5", page, ring.members,
                                            [f"{len(from_ring)} of {len(items)} comments on {page} ({share:.0%}) come from {ring.ring_id}"],
                                            "the page's apparent popularity and testimonials may be staged."))
    return rings, flags


def to_markdown(rings: list[Ring], flags: list[EngagementFlag]) -> str:
    lines = ["# Engagement ring check", "",
             f"{len(rings)} ring(s) found, {len(flags)} flag(s).", "",
             "> A flag is a question, not a finding. Fans of the same creator also comment together: look at the "
             "combination of timing, wording and account age before drawing conclusions. Use public data lawfully "
             "and in line with each platform's terms.", ""]
    if not rings:
        return "\n".join(lines + ["No rings found."]) + "\n"
    lines += ["## Rings", "", "| Ring | Members | Posts | Pages | New accounts |", "| --- | --- | ---: | --- | ---: |"]
    for r in rings:
        lines.append(f"| {r.ring_id} | {', '.join(r.members)} | {len(r.posts)} | {', '.join(r.pages)} | {len(r.new_members)} |")
    lines += ["", "## Flags", ""]
    for f in flags:
        lines.append(f"- **{f.rule_id} {f.title}** ({f.subject}): {f.explain()}")
    lines += ["", "## What to do", "", "| Rule | Action |", "| --- | --- |"]
    for rid in sorted({f.rule_id for f in flags}):
        lines.append(f"| {rid} {TITLES[rid]} | {ADVICE[rid]} |")
    return "\n".join(lines) + "\n"
