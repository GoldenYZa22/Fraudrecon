# Reconciliation report

Generated 2026-12-02 13:55 UTC. 5 cases checked, 2 flagged for review. Personal data is masked; run with --no-mask to show it.

> Flags are leads for a human investigator, not findings of fraud. Every flag lists the evidence behind it so it can be checked.

## Summary

| Case | Risk | Score | Patterns |
| --- | --- | --- | --- |
| N005 | medium | 40 | Possible identity substitution |
| N004 | medium | 25 | Location does not match address |
| N001 | low | 0 | - |
| N002 | low | 0 | - |
| N003 | low | 0 | - |

## Case N005: medium risk (40)

**Reasoning**

- **R1 Possible identity substitution.** Because the declared name does not match the record; and the identifier does match; and the date of birth does match, the applicant may be using another person's identifier or date of birth. Verify the holder of the identifier in person.

**Discrepancies**

| Field | Status | Declared | Record | Why |
| --- | --- | --- | --- | --- |
| full_name | mismatch | A. O. | O. O. | Names differ (30% similar). |

## Case N004: medium risk (25)

**Reasoning**

- **R7 Location does not match address.** Because the recorded location is not where the applicant says they live (locations are 22.2 km apart), the applicant may not live or work at the declared address. Confirm with a mapped check or field visit before relying on it.

**Discrepancies**

| Field | Status | Declared | Record | Why |
| --- | --- | --- | --- | --- |
| full_name | minor | E. O. | C. O. | Names match if emeka/chukwuemeka is a short form of the same name. |
| mapped_address | mismatch | (hidden) | (hidden) | Locations are 22.2 km apart. |
