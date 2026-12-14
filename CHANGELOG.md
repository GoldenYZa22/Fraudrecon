# Changelog

## 0.9.0 (2026-12-05)

- New `fraudrecon engagement` command: finds rings of accounts staging comments to make a scam page or post look genuine
- Method follows published coordination-detection research: co-engagement networks (Pacheco et al., ICWSM 2021), lockstep timing (Beutel et al., WWW 2013) and similar wording (TikTok CIB study, 2025)
- Links require lockstep timing or repeated wording, not just shared posts, so genuine fans and victims are not swept in
- Five explainable rules: engagement ring (C1), lockstep (C2), template comments (C3), new-account ring (C4), staged page (C5)
- Synthetic example in `examples/engagement/`
- 8 new tests (136 in total)
- Added CITATION.cff (GitHub "Cite this repository") and SECURITY.md (private vulnerability reporting)
- Tests now run on Python 3.11 to 3.14; Python 3.10 reached end of life in October 2026, so the minimum is now 3.11

## 0.8.0 (2026-12-05)

- New `fraudrecon identity` command: reads declared identity, BVN records and transaction history together to find synthetic identities and account takeover
- Eight explainable rules: identity does not match BVN (S1), shared identifiers (S2), new identity (S3), bust-out (S4), pass-through (S5), recovery then payout (K1), biometric retries on a new device (K2), unusual outflow (K3)
- Name variants matched with the existing transliteration rules; personal data masked by default
- Control recommendations for each rule in the report
- Synthetic example in `examples/identity/`
- 15 new tests (128 in total)

## 0.7.0 (2026-12-04)

- New `fraudrecon insider` command: reports control gaps in an access register (shared logins, leavers with access, unvaulted or dormant admin accounts, toxic duty combinations) and links them to behaviour flags from `timeline` and `payments`
- Seven gap rules (G1 to G7), each mapped to a framework layer and a fix
- New `docs/self-assessment.html`: a 20-question, five-layer self-assessment with scores and a fix list, running entirely in the browser
- Synthetic example in `examples/insider/`
- 11 new tests (113 in total)

## 0.6.0 (2026-12-04)

- New `fraudrecon payments` command: audits loan reconciliations against bank and payment-gateway records to expose staff marking loans paid without the money arriving
- Eight explainable rules: paid with no money (A1), amount short (A2), no second approver (A3), approver pattern (A4), repeat pairing (A5), out of hours (A6), re-borrowing (A7), known link (A8)
- Per-approver summary and control recommendations in the report
- Each payment matches at most one reconciliation
- Synthetic example in `examples/payments/`
- 13 new tests (102 in total)

## 0.5.0 (2026-12-04)

- New `fraudrecon energy` command: checks meter readings and small-scale generation such as rooftop solar
- Eight explainable rules: reading went backwards (E1), meter stopped (E2), consumption collapse (E3), readings look made up (E4), generation above capacity (E5), export exceeds generation (E6), generation before installation (E7), equipment at two sites (E8)
- Legitimate meter exchanges are recognised and not flagged
- Synthetic example of ten sites in `examples/energy/`, including a genuine household and a legitimate meter exchange
- 17 new tests (89 in total)

## 0.4.0 (2026-12-04)

- New `fraudrecon planting` command: verifies tree-planting claims for grants, contractor payments and offset schemes
- Eight explainable rules: duplicate location (P1), outside the declared site (P2), reused photo (P3), mirrored or edited photo (P4), typed coordinates (P5), edited after inspection (P6), impossible dates (P7), implausible recording pace (P8)
- Perceptual photo fingerprints detect flipped and near-identical copies (optional Pillow); exact reuse needs no extra packages
- Coordinates rounded to about 1 km in reports by default
- New guide: data and security rules for community mapping volunteers (`docs/VOLUNTEER_SECURITY_GUIDE.md`)
- Synthetic example with generated photos in `examples/planting/`
- 17 new tests (72 in total)

## 0.3.0 (2026-12-02)

- Transliteration-aware name matching: known spelling variants (Muhammad / Mohammed, Aishat / Aisha, Oluwaseun / Oluseun) match, and common short forms (Seun / Oluwaseun, Emeka / Chukwuemeka, Tunde / Babatunde) are graded minor with the reason given
- Different names that only share an ending (Adeola / Oluola) are still treated as different
- New `location` field type: compares mapped GPS coordinates by distance, with a tolerance in km
- New rule R7: location does not match the declared address
- Coordinates are always hidden in reports
- New example: `examples/names_and_locations/`
- 15 new tests (55 in total)

## 0.2.0 (2026-12-02)

- New `fraudrecon timeline` command for insider-fraud investigations: merges activity logs, transactions and call records into one timeline
- Five explainable rules: action straight after contact (T1), access outside portfolio (T2), out-of-hours activity (T3), unexplained change (T4), cluster across incidents (T5)
- Clock-drift correction per source (`--offset calls=+120`)
- Per-account timelines in the report, including linked calls
- Phone numbers masked by default
- Synthetic example data in `examples/timeline/`
- 14 new tests (40 in total)

## 0.1.0 (2026-12-01)

- First release: explainable reconciliation of declared data against records
- Field comparators for names, dates, IDs, phones, addresses and amounts
- Rules R1–R6 and cross-case linking
- Markdown and JSON reports with personal data masked by default
