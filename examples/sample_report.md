# Reconciliation report

Generated 2026-12-01 22:31 UTC. 9 cases checked, 8 flagged for review. Personal data is masked; run with --no-mask to show it.

> Flags are leads for a human investigator, not findings of fraud. Every flag lists the evidence behind it so it can be checked.

## Summary

| Case | Risk | Score | Patterns |
| --- | --- | --- | --- |
| C002 | medium | 40 | Possible identity substitution |
| C003 | medium | 30 | Possible synthetic or borrowed identity |
| C007 | medium | 30 | Shared details with 1 other case(s) |
| C008 | medium | 30 | Shared details with 1 other case(s) |
| C005 | medium | 25 | Possible inflated amount |
| C004 | low | 20 | Contact details changed |
| C009 | low | 20 | No reference record |
| C006 | low | 10 | Pattern of small discrepancies |
| C001 | low | 0 | - |

Reference records with no declared case: C010.

## Case C002: medium risk (40)

**Reasoning**

- **R1 Possible identity substitution.** Because the declared name does not match the record; and the identifier does match; and the date of birth does match, the applicant may be using another person's identifier or date of birth. Verify the holder of the identifier in person.

**Discrepancies**

| Field | Status | Declared | Record | Why |
| --- | --- | --- | --- | --- |
| full_name | mismatch | T. B. | K. O. | Names differ (52% similar). |

## Case C003: medium risk (30)

**Reasoning**

- **R2 Possible synthetic or borrowed identity.** Because the name matches the record; and the date of birth does not; and the identifier does not, the name may be attached to fabricated or borrowed identity details. Check the identifier with the issuing authority.

**Discrepancies**

| Field | Status | Declared | Record | Why |
| --- | --- | --- | --- | --- |
| date_of_birth | mismatch | ********30 | ********21 | Dates differ by about 15.4 years. |
| national_id | mismatch | *********66 | *********44 | Identifiers differ (8 characters changed). |

## Case C007: medium risk (30)

- **Cross-case link.** The same phone is declared by 2 applicants with different names (also in case C008).

## Case C008: medium risk (30)

- **Cross-case link.** The same phone is declared by 2 applicants with different names (also in case C007).

## Case C005: medium risk (25)

**Reasoning**

- **R4 Possible inflated amount.** Because the declared monthly_income is materially higher than the verified figure (declared amount is 200% higher than the record), the application may overstate income or value. Request primary evidence such as statements.

**Discrepancies**

| Field | Status | Declared | Record | Why |
| --- | --- | --- | --- | --- |
| monthly_income | mismatch | 450000 | 150000 | Declared amount is 200% higher than the record. |

## Case C004: low risk (20)

**Reasoning**

- **R3 Contact details changed.** Because the identity details match the record; and the phone does not match; and the address does not match, contact details may have been changed without an update, which is a common step in account takeover. Confirm through a channel already on record.

**Discrepancies**

| Field | Status | Declared | Record | Why |
| --- | --- | --- | --- | --- |
| phone | mismatch | *********22 | *********88 | Phone numbers differ. |
| address | mismatch | *************************na | ****************************ja | Addresses differ (44% similar). |

## Case C009: low risk (20)

No reference record was found for this case. Confirm that the applicant exists in the system of record.

## Case C006: low risk (10)

**Reasoning**

- **R5 Pattern of small discrepancies.** Because 4 fields have small discrepancies (full_name, date_of_birth, national_id, phone), the discrepancies may be careless or deliberate. Individually minor, together they warrant a closer look.

**Discrepancies**

| Field | Status | Declared | Record | Why |
| --- | --- | --- | --- | --- |
| full_name | minor | C. O. | C. O. | Names are close (89% similar): possible spelling variant or typo. |
| date_of_birth | minor | ********05 | ********03 | Day and month are transposed: likely a date-format error. |
| national_id | minor | *********1O | *********10 | Identifiers differ by one character: possible typo. |
| phone | minor | *********78 | *********77 | Phone numbers differ by one digit: possible typo. |
