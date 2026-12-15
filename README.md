# fraudrecon

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25249683.svg)](https://doi.org/10.5281/zenodo.25249683)

**Explainable reconciliation for fraud investigators.** fraudrecon compares what an applicant declared, or what a field visit found, against the system of record. It explains every discrepancy in plain English and links cases that share details across different identities.

**Try it:** [Fraud defence self-assessment](https://goldenyza22.github.io/Fraudrecon/self-assessment.html): 20 questions across five layers, with a score and a fix list. It runs in your browser.

It is built for investigators, not data scientists. Every flag comes with the argument behind it, so a person can check it, challenge it, and record it as evidence.

```
R1 Possible identity substitution. Because the declared name does not match the
record; and the identifier does match; and the date of birth does match, the
applicant may be using another person's identifier or date of birth. Verify the
holder of the identifier in person.
```

## Why

In digital lending and benefits, many frauds show up as small inconsistencies between what someone says and what the records hold. Investigators usually check these by hand, one case at a time. That is slow, it varies between investigators, and it misses patterns that only appear across cases, such as one phone number behind five "different" applicants.

fraudrecon makes that reasoning systematic:

1. **Normalise** both sides, so formatting is not mistaken for fraud (`+234 803…` vs `0803…`, `Ave` vs `Avenue`, day-first dates, titles, word order).
2. **Compare** each field and grade the result as `match`, `minor` (likely typo or format), `mismatch`, or missing, with a reason.
3. **Infer** which known fraud pattern the discrepancies fit, using explicit rules written as premises and a conclusion.
4. **Link** cases that share an identifier, phone or address across different names.
5. **Report** in Markdown and JSON, with personal data masked by default.

## Quick start

Needs Python 3.11 or later. No third-party packages.

```bash
python -m fraudrecon examples/declared.csv examples/reference.csv \
    -c examples/fields.json -o report.md --json report.json
```

See [`examples/sample_report.md`](examples/sample_report.md) for the output. All example data is synthetic.

## Configuration

A JSON file names the key column and describes each field:

```json
{
  "key": "case_id",
  "fields": [
    {"column": "full_name", "type": "name"},
    {"column": "date_of_birth", "type": "date", "role": "dob"},
    {"column": "national_id", "type": "id", "link": true},
    {"column": "phone", "type": "phone", "link": true},
    {"column": "address", "type": "address", "link": true},
    {"column": "monthly_income", "type": "amount", "tolerance": 0.05}
  ]
}
```

| Key | Meaning |
| --- | --- |
| `type` | How to compare: `name`, `date`, `id`, `phone`, `address`, `amount`, `location`, `text` |
| `role` | What the field means to the rules: `name`, `dob`, `id`, `phone`, `address`, `amount`, `location`. Defaults to the type (`date` defaults to `dob`). |
| `link` | Index this field across all cases to find shared values |
| `tolerance` | For amounts, the fraction treated as a match (default 0.01). For locations, the distance in km treated as a match (default 0.5) |

## Rules

| Rule | Pattern | Premises |
| --- | --- | --- |
| R1 | Possible identity substitution | Name mismatches, but the ID or date of birth matches |
| R2 | Possible synthetic or borrowed identity | Name matches, but the date of birth and ID both mismatch |
| R3 | Contact details changed | Identity matches, but the phone or address mismatches |
| R4 | Possible inflated amount | Declared amount is materially higher than the record |
| R5 | Pattern of small discrepancies | Three or more minor discrepancies |
| R6 | Information withheld | Two or more fields held on record were not declared |
| R7 | Location does not match address | Mapped coordinates for the declared address are far from the location on record |
| Link | Shared details | Same ID, phone or address declared under different names |

Scores add up the rule weights (capped at 100): **low** under 25, **medium** 25–49, **high** 50 or more. The score ranks the review queue; it is not a verdict.

## Options

| Option | Effect |
| --- | --- |
| `-o FILE` | Write the Markdown report to a file |
| `--json FILE` | Also write a JSON report |
| `--no-mask` | Show personal data in reports (masked by default) |
| `--fail-on medium\|high` | Exit with code 2 if any case reaches that band, for use in pipelines |

## Names and locations

**Transliteration-aware names.** Many names have several accepted spellings, or common short forms. fraudrecon recognises them explicitly, and says which rule it used:

| Declared | Record | Result |
| --- | --- | --- |
| Muhammad Bello | Mohammed Bello | match: known spelling variant |
| Aishat Yusuff | Aisha Yusuf | match: known spelling variants |
| Oluwaseun Adeyemi | Oluseun Adeyemi | match: Oluwa- and Olu- are the same prefix |
| Seun Adeyemi | Oluwaseun Adeyemi | minor: Seun is a short form |
| Emeka Obi | Chukwuemeka Obi | minor: Emeka is a short form |
| Adeola Ojo | Oluola Ojo | mismatch: different names that share an ending |

Short forms count as minor, not a full match, because a short form can also be how someone borrows a relative's identity. The variant lists in `fraudrecon/names.py` focus on names common in Nigeria and are easy to extend.

**Location checks.** Investigators often confirm an address by mapping it: placing the declared address on a map and comparing its GPS coordinates with where the applicant was verified or visited. A `location` field takes `latitude, longitude` and compares distances. Within the tolerance is a match, up to four times the tolerance is minor (GPS drift, a nearby landmark), and beyond that is a mismatch, which triggers rule R7. Coordinates are always hidden in reports, because they can reveal where someone lives.

```bash
python -m fraudrecon examples/names_and_locations/declared.csv \
    examples/names_and_locations/reference.csv -c examples/names_and_locations/fields.json
```

## Timeline analysis for insider fraud

When fraud involves someone on the inside, the question becomes: who touched the account, and when? `fraudrecon timeline` merges activity logs, transaction data and call records into one timeline. It corrects known clock drift and flags patterns worth a human look.

```bash
python -m fraudrecon timeline examples/timeline/logs.csv examples/timeline/calls.csv \
    examples/timeline/transactions.csv -a examples/timeline/assignments.csv \
    -i examples/timeline/incidents.csv --offset calls=+120 -o timeline.md
```

See [`examples/timeline/sample_timeline_report.md`](examples/timeline/sample_timeline_report.md) for the output.

**Inputs** (CSV)

| File | Columns |
| --- | --- |
| Events (one or more files) | `timestamp`, `agent`, `account`, `action`, optional `source`, `counterparty`, `details`. Without `source`, the file name is used (`calls.csv` gives `calls`). |
| Assignments (`-a`) | `account`, `agent`, optional `phone` (the number registered to the account) |
| Incidents (`-i`) | `account` for each confirmed fraud case |

Sensitive actions: `edit`, `update`, `change_bank`, `change_phone`, `change_address`, `change_email`, `approve`, `disburse`, `export`, `reset_device`, `override`. Contacts: `call_in`, `call_out`, `call`. Requests: `request`, `ticket`, `complaint`.

**Rules**

| Rule | Pattern | Premises |
| --- | --- | --- |
| T1 | Action straight after contact | A sensitive action by an agent within the window (default 15 minutes) after a call they handled, not with the account holder's registered number |
| T2 | Access outside portfolio | A sensitive action on an account assigned to another agent |
| T3 | Out-of-hours activity | A sensitive action outside working hours (default 08:00–18:00, weekends off) |
| T4 | Unexplained change | A sensitive change with no call, ticket or request for that account in the previous 24 hours |
| T5 | Cluster across incidents | One agent viewed or changed two or more confirmed incident accounts |

**Options:** `--window MINUTES`, `--hours 08:00-18:00`, `--weekends`, `--offset SOURCE=SECONDS` (repeatable), `-o`, `--json`, `--no-mask`.

**A timeline shows sequence, not guilt.** Clocks drift, logins get shared, and some roles touch more risky accounts. Correct clock offsets before comparing, look for innocent explanations, give the agent a chance to explain, and follow your organisation's HR, legal and data protection rules.

## Reconciliation audit: who marked it paid?

In a common insider scheme, a staff member with reconciliation access marks a customer's loan as repaid without any payment reaching the company, and takes cash from the customer privately. The approval sits under the staff member's own access, and the bank or payment-gateway records show no money. `fraudrecon payments` matches the two.

```bash
python -m fraudrecon payments examples/payments/loans.csv examples/payments/reconciliations.csv \
    examples/payments/payments.csv -l examples/payments/links.csv -o audit.md
```

See [`examples/payments/sample_report.md`](examples/payments/sample_report.md). All example data is synthetic.

| Rule | Pattern | Premises |
| --- | --- | --- |
| A1 | Paid with no money | Marked paid, but no payment with that reference, or for that loan within 3 days, in the payment records |
| A2 | Amount short | Payment matched, but for less than was marked paid |
| A3 | No second approver | A manual reconciliation approved by one person alone |
| A4 | Approver pattern | One approver behind 2 or more unmatched reconciliations |
| A5 | Repeat pairing | One approver manually reconciling 2 or more loans for the same customer |
| A6 | Out of hours | A manual reconciliation at night or at a weekend |
| A7 | Re-borrowing | A new loan within 60 days of an unmatched "repayment" |
| A8 | Known link | Approver and customer linked in investigation records |

**Inputs.** Loans CSV: `loan_id`, `customer_id`, `amount`, `disbursed_at`. Reconciliations CSV: `rec_id`, `loan_id`, `marked_at`, `amount`, `approver`, `method` (`auto` or `manual`), and optionally `reference`, `second_approver`. Payments CSV (bank or gateway): `reference`, `amount`, `received_at`, and optionally `loan_id`. Links CSV (optional): `approver`, `customer_id`.

Each payment can match only one reconciliation, so a single receipt cannot be used to close two loans. The report ends with control recommendations, such as a second approver for manual reconciliations and separating collection from reconciliation duties.

## Tree-planting claim verification

Wherever money depends on trees being planted, counted or cared for (grants, contractor payments, carbon or offset schemes), claims can be inflated. `fraudrecon planting` checks a register of planting claims against simple physical and procedural facts and explains every flag.

```bash
python -m fraudrecon planting examples/planting/claims.csv \
    -s examples/planting/sites.csv -p examples/planting/photos -o planting.md
```

See [`examples/planting/sample_report.md`](examples/planting/sample_report.md). All example data and photos are synthetic.

| Rule | Pattern | Premises |
| --- | --- | --- |
| P1 | Duplicate location | Two different trees recorded within 3 m (configurable) |
| P2 | Outside the declared site | Further from the site centre than its radius |
| P3 | Reused photo | The same photo file supports more than one claim |
| P4 | Mirrored or edited photo | A photo is a flipped or near-identical copy of another (needs Pillow) |
| P5 | Coordinates look typed | Fewer than 5 decimal places, unlike a GPS fix |
| P6 | Edited after inspection | The record changed after it was inspected |
| P7 | Impossible dates | Planted after it was recorded, or in the future |
| P8 | Implausible pace | One recorder logging more than 40 trees an hour (configurable) |

**Inputs.** Claims CSV: `claim_id`, `tree_id`, `site_id`, `coordinates` (`latitude, longitude`), `recorder`, `planted_date`, `recorded_at`, and optionally `inspected_at`, `last_edited_at`, `photo`, `species`. Sites CSV: `site_id`, `coordinates`, `radius_km`.

**Photos.** Exact reuse (P3) needs nothing extra. Mirrored and edited copies (P4) use a perceptual fingerprint and need the optional Pillow package: `pip install pillow`. Without it, the report says P4 was not checked.

**Privacy.** Coordinates are rounded to about 1 km in reports by default, because exact locations of rare or valuable trees can attract theft or damage. Use `--no-mask` to show them in full.

For volunteers, see the one-page [data and security rules for community mapping projects](docs/VOLUNTEER_SECURITY_GUIDE.md).

## Energy fraud: meters and small-scale generation

Energy fraud ranges from tampering with a meter to cut bills, to inflating solar generation to claim more payments, to moving or reselling stolen panels and inverters. `fraudrecon energy` checks meter registers and readings against physical facts.

```bash
python -m fraudrecon energy examples/energy/meters.csv examples/energy/readings.csv \
    -e examples/energy/equipment.csv -o energy.md
```

See [`examples/energy/sample_report.md`](examples/energy/sample_report.md). All example data is synthetic.

| Rule | Pattern | Premises |
| --- | --- | --- |
| E1 | Reading went backwards | A cumulative reading fell with no recorded meter exchange |
| E2 | Meter stopped | An import meter unchanged for 3+ readings over 60+ days |
| E3 | Consumption collapse | Daily use in the last two periods below 30% of the site's own history |
| E4 | Readings look made up | 75%+ of 4 or more customer readings end in 0 or 5 |
| E5 | Generation above capacity | More energy than installed capacity allows, even at a 25% capacity factor |
| E6 | Export exceeds generation | The site exported more than it generated over the same dates |
| E7 | Generation before installation | Output recorded before the installation date |
| E8 | Equipment at two sites | The same panel, inverter, battery or meter serial at more than one site |

**Inputs.** Meters CSV: `meter_id`, `site_id`, `kind` (`import`, `export` or `generation`), and optionally `serial`, `installed_date`, `capacity_kw`. Readings CSV: `meter_id`, `read_date`, `reading` (cumulative kWh), and optionally `source` (`customer`, `smart`, `engineer`, `estimated`) and `replaced` (`yes` on the first reading after a meter exchange). Equipment CSV (optional): `serial`, `kind`, `site_id`.

**Limits.** The capacity ceiling is deliberately generous, so E5 catches gross overstatement, not small errors. Many flags have innocent explanations: an empty property, a faulty meter, a change of occupant, or a data entry slip.

## Engagement rings: staged comments

`fraudrecon engagement` finds groups of accounts that fill a page's comments with praise and payout "proof" to make a scam look genuine. It follows published coordination-detection methods: a network of accounts linked by commenting on the same posts ([Pacheco et al., ICWSM 2021](https://ojs.aaai.org/index.php/ICWSM/article/view/18075)), strengthened by lockstep timing ([Beutel et al., CopyCatch, WWW 2013](https://ai.meta.com/research/publications/copycatch-stopping-group-attacks-by-spotting-lockstep-behavior-in-social-networks/)) and similar wording ([CIB on TikTok, 2025](https://arxiv.org/abs/2505.10867)). Being on the same posts is not enough: a link needs lockstep timing or repeated wording too, so genuine fans and victims asking questions are not swept in.

```bash
fraudrecon engagement examples/engagement/comments.csv \
  --accounts examples/engagement/accounts.csv --today 2026-12-05 -o engagement.md
```

| Rule | What it looks for |
| --- | --- |
| C1 Engagement ring | Accounts that repeatedly comment on the same posts together |
| C2 Lockstep commenting | Ring members commenting within minutes of each other, post after post |
| C3 Template comments | Ring members repeating each other's wording, such as payout testimonials |
| C4 New-account ring | Most members created recently |
| C5 Staged page | Most of a page's comments come from one ring |

The example is invented: a "make someone rich" page propped up by five new accounts, three genuine users asking questions, and a genuine bakery page with organic fans. Only the five are flagged. Use public data lawfully and in line with each platform's terms. See [examples/engagement/sample_report.md](examples/engagement/sample_report.md).

## Synthetic identity and account takeover

`fraudrecon identity` reads three things together: what each customer declared, the BVN record, and the account's transaction history. Identity checks alone miss a synthetic identity that behaves well; transaction monitoring alone misses who is really behind the account. Together they catch both, including takeovers helped by AI, such as deepfake or replayed selfie videos used to pass re-verification.

```bash
fraudrecon identity examples/identity/customers.csv examples/identity/bvn_records.csv \
  examples/identity/events.csv -o identity.md
```

| Rule | What it looks for |
| --- | --- |
| S1 Identity does not match BVN | Declared name, date of birth or phone disagree with the BVN record, or the BVN is unknown. A partial match suggests real and invented details combined. |
| S2 Shared identifiers | One BVN, ID, phone, device or selfie behind different names |
| S3 New identity | BVN enrolled shortly before the application |
| S4 Bust-out | On-time repayments on small loans, then a much larger loan and money out, with no repayment since |
| S5 Pass-through | Money in from several senders, then most of it out within a day (mule account) |
| K1 Recovery then payout | A reset, SIM swap or contact change on a new device, then a new beneficiary or money out within hours |
| K2 Biometric retries on a new device | Failed selfie checks then a pass on a device not used before |
| K3 Unusual outflow | A transfer far above the customer's normal |

Name variants such as Oluwaseun and Oluseun are treated as the same name. BVNs, phones, devices and photo references are masked in reports unless you pass `--show-personal-data`. The example uses invented BVNs starting 990, which are not real. See [examples/identity/sample_report.md](examples/identity/sample_report.md).

## Insider risk: fix the controls first

`fraudrecon insider` reads an access register (who can log in to what, with which permissions) and a staff list, and reports the control gaps that let one person act alone, unseen or under someone else's name. If you also pass the JSON output of the `timeline` and `payments` checks, it shows which gap each flagged behaviour passed through.

```bash
fraudrecon insider examples/insider/accounts.csv examples/insider/staff.csv \
  --timeline examples/insider/timeline_flags.json \
  --payments examples/insider/payments_flags.json -o insider.md
```

| Gap | What it means | Layer |
| --- | --- | --- |
| G1 | A login shared by more than one person | Access |
| G2 | A leaver whose access is still active | Access |
| G3 | An admin-level login outside the password vault | Access |
| G4 | An admin-level login unused for 90+ days | Access |
| G5 | One person holds a toxic pair of duties, such as collect and reconcile | Process |
| G6 | Staff could act on accounts outside their portfolio | Access |
| G7 | Manual approvals went through with no second approver | Process |

The report lists controls to fix first and people second. It is built for strengthening processes and fair investigations, not for monitoring staff. See [examples/insider/sample_report.md](examples/insider/sample_report.md).

### Self-assessment

The [self-assessment](https://goldenyza22.github.io/Fraudrecon/self-assessment.html) (source in [docs/self-assessment.html](docs/self-assessment.html)) is a 20-question checklist across the five layers of Human-Centred Fraud Defence (People, Access, Process, Detection, Learning). Open it in a browser to get a score for each layer and a fix list. Nothing is sent anywhere.

## Responsible use

- **Flags are leads, not findings.** A person decides. The tool never labels anyone a fraudster.
- **Privacy by default.** Reports mask names, IDs, phones, dates and addresses unless `--no-mask` is set.
- **Explainability.** Every flag can be traced to specific fields and a stated rule, which supports fair decisions and audit.
- **Minimise data.** Configure only the fields you need, and follow your organisation's data protection rules.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Roadmap

- [ ] Rules defined in JSON, so teams can add their own without code
- [x] Transliteration-aware name matching (e.g. Yoruba, Igbo, Hausa and Arabic spellings) (v0.3)
- [x] Location checks from mapped GPS coordinates (v0.3)
- [x] Tree-planting claim verification, with photo reuse and mirroring checks (v0.4)
- [x] Energy fraud checks for meters and small-scale generation (v0.5)
- [x] Reconciliation audit for insider collusion (v0.6)
- [ ] Half-hourly smart meter data: night-time generation and usage-pattern checks
- [ ] Device and IP fields for cross-case linking
- [x] Timeline correlation of activity logs and call records (v0.2)
- [ ] Network view of linked cases (Graphviz output)
- [ ] HTML report with filtering

Contributions and issues are welcome.

## Licence

MIT. See [LICENSE](LICENSE).
