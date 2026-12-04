# Insider-risk view

9 control gaps found. Fix these first: they are what lets one person act alone, unseen or under another name.

> This view is built from work access records and the outputs of other fraudrecon checks. It is for strengthening processes and supporting fair investigations, not for monitoring staff. A flag is a question, not a finding.

## Controls to fix

| Gap | Layer | How many | Fix |
| --- | --- | --- | --- |
| G1 Shared account | Access | 1 | Replace each shared login with personal accounts; vault any account that must stay shared. |
| G2 Leaver with access | Access | 1 | Disable access on a leaver's last day, as a step in the exit process. |
| G3 Privileged account outside the vault | Access | 1 | Move admin-level passwords into a vault with check-out records and rotation. |
| G4 Dormant privileged account | Access | 1 | Disable dormant admin accounts, and review privileged access every quarter. |
| G5 Toxic combination | Process | 2 | Split the duties between different people, or require a second approver for one of them. |
| G6 Access not limited to portfolio | Access | 1 | Limit each person's access to their own portfolio, with a recorded handover for cover. |
| G7 Manual approvals without a second approver | Process | 2 | Make a second approver mandatory in the system for every manual reconciliation. |

### Details

- **G1 Shared account.** Because login 'recon-shared' is used by 2 people (REC-02, REC-04), so its actions cannot be traced to one person.
- **G2 Leaver with access.** Because LV-11 left on 2026-09-30, but login 'lv11' is still active.
- **G3 Privileged account outside the vault.** Because admin-level login 'ops-admin' is not held in a password vault.
- **G4 Dormant privileged account.** Because admin-level login 'db-admin' has not been used since 2026-06-02 (185 days).
- **G5 Toxic combination.** Because ADM-01 can change bank details and approve payouts, so one person could commit and conceal a fraud.
- **G5 Toxic combination.** Because REC-03 can collect money and reconcile the same accounts, so one person could commit and conceal a fraud.
- **G6 Access not limited to portfolio.** Because AG-07 was able to act on accounts assigned to someone else.
- **G7 Manual approvals without a second approver.** Because the system let REC-03 approve manual reconciliations alone.
- **G7 Manual approvals without a second approver.** Because the system let REC-04 approve manual reconciliations alone.

## Where behaviour flags meet control gaps

Behaviour flags from the timeline and payments checks, beside the control gaps each person's access passes through. A flag that passed through a gap shows which control would have stopped it.

| Person | Behaviour score | Behaviour flags | Control gaps on their access |
| --- | --- | --- | --- |
| AG-07 | 100 | T1 Action straight after contact, T2 Access outside portfolio, T3 Out-of-hours activity, T4 Unexplained change, T5 Cluster across incidents | G6 Access not limited to portfolio |
| REC-03 | 100 | A1 Paid with no money, A3 No second approver, A4 Approver pattern, A5 Repeat pairing, A6 Out of hours, A7 Re-borrowing, A8 Known link | G5 Toxic combination, G7 Manual approvals without a second approver |
| AG-05 | 55 | T1 Action straight after contact, T4 Unexplained change | none found |
| REC-01 | 30 | A2 Amount short | none found |
| REC-04 | 25 | A3 No second approver, A6 Out of hours | G1 Shared account, G7 Manual approvals without a second approver |
