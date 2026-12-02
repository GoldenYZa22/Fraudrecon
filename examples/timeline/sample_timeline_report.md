# Timeline report

14 events from 3 sources: calls, logs, transactions. 9 flags across 2 agents.

> A timeline shows sequence, not guilt. Clocks drift, logins get shared and some roles touch more risky accounts. Treat each flag as a question to answer, give the agent a chance to explain, and follow your organisation's policy and data protection rules.

Clock corrections applied: calls +120s.

## Agents

| Agent | Score | Flags |
| --- | --- | --- |
| AG-07 | 100 | T1 Action straight after contact; T2 Access outside portfolio; T3 Out-of-hours activity; T4 Unexplained change; T5 Cluster across incidents |
| AG-05 | 55 | T1 Action straight after contact; T4 Unexplained change |

## Flags

- **T5 Cluster across incidents** (AG-07, A102, A103, A104). Because 3 accounts are confirmed incidents; and agent AG-07 viewed or changed 3 of them (A102, A103, A104), the agent is a common thread worth examining. Rule out innocent explanations such as a shared queue or team role.
- **T1 Action straight after contact** (AG-05, A103). Because agent AG-05 was on a call (call in) at 2026-11-03 16:42; and 8 minutes later the same agent performed 'edit' on account A103; and the number on that call is not the one registered to the account, the change may have been made on someone's instructions. Identify who was on the call and whether the customer asked for the change.
- **T1 Action straight after contact** (AG-07, A104). Because agent AG-07 was on a call (call in) at 2026-11-02 14:07; and 8 minutes later the same agent performed 'change_bank' on account A104; and the number on that call is not the one registered to the account, the change may have been made on someone's instructions. Identify who was on the call and whether the customer asked for the change.
- **T1 Action straight after contact** (AG-07, A102). Because agent AG-07 was on a call (call out) at 2026-11-02 21:31; and 9 minutes later the same agent performed 'change_bank' on account A102; and the number on that call is not the one registered to the account, the change may have been made on someone's instructions. Identify who was on the call and whether the customer asked for the change.
- **T2 Access outside portfolio** (AG-07, A102). Because account A102 is assigned to AG-03; and agent AG-07 performed 'change_bank' on it at 2026-11-02 21:40, there may be no business reason for this access. Check for a handover, cover arrangement or request.
- **T4 Unexplained change** (AG-05, A103). Because agent AG-05 performed 'edit' on account A103 at 2026-11-03 16:50; and there is no call, ticket or request for that account in the previous 24 hours, the change has no visible trigger. Ask what prompted it and look for evidence outside these records.
- **T4 Unexplained change** (AG-07, A104). Because agent AG-07 performed 'change_bank' on account A104 at 2026-11-02 14:15; and there is no call, ticket or request for that account in the previous 24 hours, the change has no visible trigger. Ask what prompted it and look for evidence outside these records.
- **T4 Unexplained change** (AG-07, A102). Because agent AG-07 performed 'change_bank' on account A102 at 2026-11-02 21:40; and there is no call, ticket or request for that account in the previous 24 hours, the change has no visible trigger. Ask what prompted it and look for evidence outside these records.
- **T3 Out-of-hours activity** (AG-07, A102). Because agent AG-07 performed 'change_bank' on account A102 at 2026-11-02 21:40; and that is outside working hours, the activity may have been timed to avoid supervision. Check shift records and whether the login was the agent's own.

## Timeline: account A102

| Time | Source | Agent | Action | Counterparty | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-11-02 21:31:00 | calls | AG-07 | call_out | *********77 | - |
| 2026-11-02 21:36:00 | logs | AG-07 | view | - | - |
| 2026-11-02 21:40:00 | logs | AG-07 | change_bank | - | Payout account changed |
| 2026-11-02 22:10:00 | transactions | - | payout | - | NGN 180000 to new bank account |

## Timeline: account A103

| Time | Source | Agent | Action | Counterparty | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-11-02 21:44:00 | logs | AG-07 | view | - | - |
| 2026-11-03 16:42:00 | calls | AG-05 | call_in | *********78 | - |
| 2026-11-03 16:50:00 | logs | AG-05 | edit | - | Name field edited |

## Timeline: account A104

| Time | Source | Agent | Action | Counterparty | Details |
| --- | --- | --- | --- | --- | --- |
| 2026-11-02 14:07:00 | calls | AG-07 | call_in | *********77 | - |
| 2026-11-02 14:15:00 | logs | AG-07 | change_bank | - | Payout account changed |
| 2026-11-02 15:02:00 | transactions | - | payout | - | NGN 250000 to new bank account |
