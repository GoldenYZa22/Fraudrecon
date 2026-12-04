# Reconciliation audit report

30 reconciliations by 4 approvers checked against the payment records.

> A flag is a question, not a finding. Payments can arrive late, under another reference or through another channel. Give each approver the chance to explain, and follow your organisation's HR, legal and data protection rules.

## Approvers

| Approver | Risk | Score | Reconciliations | Manual | No matching payment | Rules |
| --- | --- | --- | --- | --- | --- | --- |
| REC-03 | high | 100 | 3 | 3 | 3 | A1, A3, A4, A5, A6, A7, A8 |
| REC-01 | medium | 30 | 10 | 1 | 0 | A2 |
| REC-04 | medium | 25 | 6 | 1 | 0 | A3, A6 |
| REC-02 | - | 0 | 11 | 1 | 0 | - |

## Reasoning

- **A1 Paid with no money** (REC-03; LN-3001). Because loan LN-3001 (customer CUS-207) was marked paid for 75,000 by REC-03 on 2026-07-02 21:47; and no payment with that reference, or for that loan within 3 days, appears in the payment records, the loan may have been closed without the money reaching the company. Trace the payment with the customer and the bank.
- **A1 Paid with no money** (REC-03; LN-3002). Because loan LN-3002 (customer CUS-207) was marked paid for 100,000 by REC-03 on 2026-09-13 22:05; and no payment with that reference, or for that loan within 3 days, appears in the payment records, the loan may have been closed without the money reaching the company. Trace the payment with the customer and the bank.
- **A1 Paid with no money** (REC-03; LN-3003). Because loan LN-3003 (customer CUS-212) was marked paid for 50,000 by REC-03 on 2026-07-21 19:12; and no payment with that reference, or for that loan within 3 days, appears in the payment records, the loan may have been closed without the money reaching the company. Trace the payment with the customer and the bank.
- **A8 Known link** (REC-03; LN-3001). Because REC-03 reconciled loan LN-3001 for customer CUS-207; and investigation records show the two have been in contact, there may be a conflict of interest or collusion. Review the relationship and every loan the approver closed for this customer.
- **A8 Known link** (REC-03; LN-3002). Because REC-03 reconciled loan LN-3002 for customer CUS-207; and investigation records show the two have been in contact, there may be a conflict of interest or collusion. Review the relationship and every loan the approver closed for this customer.
- **A4 Approver pattern** (REC-03; LN-3001, LN-3003, LN-3002). Because REC-03 marked 3 loans as paid with no matching payment; and together they total 225,000, this is a pattern, not a one-off error. Review all of this approver's reconciliations.
- **A5 Repeat pairing** (REC-03; LN-3001, LN-3002). Because REC-03 manually reconciled 2 loans for customer CUS-207; and manual reconciliations are normally spread across staff, the approver and customer may be working together. Check how these loans were assigned.
- **A7 Re-borrowing** (REC-03; LN-3001, LN-3002). Because loan LN-3001 was marked paid with no matching payment on 2026-07-02; and customer CUS-207 received new loan LN-3002 for 100,000 on 2026-08-14, the false repayment may have unlocked new credit. Hold further lending to this customer until the repayment is confirmed.
- **A7 Re-borrowing** (REC-03; LN-3002, LN-3004). Because loan LN-3002 was marked paid with no matching payment on 2026-09-13; and customer CUS-207 received new loan LN-3004 for 100,000 on 2026-09-20, the false repayment may have unlocked new credit. Hold further lending to this customer until the repayment is confirmed.
- **A6 Out of hours** (REC-03; LN-3001). Because REC-03 manually reconciled loan LN-3001 at Thursday 21:47; and that is outside normal working hours, the action may have been timed to avoid oversight. Check whether the approver was on shift.
- **A6 Out of hours** (REC-03; LN-3002). Because REC-03 manually reconciled loan LN-3002 at Sunday 22:05; and that is outside normal working hours, the action may have been timed to avoid oversight. Check whether the approver was on shift.
- **A6 Out of hours** (REC-03; LN-3003). Because REC-03 manually reconciled loan LN-3003 at Tuesday 19:12; and that is outside normal working hours, the action may have been timed to avoid oversight. Check whether the approver was on shift.
- **A3 No second approver** (REC-03; LN-3001). Because loan LN-3001 was reconciled manually by REC-03 alone, one person could close a loan without anyone checking. Require a second approver for manual reconciliations.
- **A3 No second approver** (REC-03; LN-3002). Because loan LN-3002 was reconciled manually by REC-03 alone, one person could close a loan without anyone checking. Require a second approver for manual reconciliations.
- **A3 No second approver** (REC-03; LN-3003). Because loan LN-3003 was reconciled manually by REC-03 alone, one person could close a loan without anyone checking. Require a second approver for manual reconciliations.
- **A2 Amount short** (REC-01; LN-2003). Because loan LN-2003 was marked paid for 80,000 by REC-01; and the matching payment PAY-60003 was only 50,000, the balance may have been written off without authority. Check who approved the difference.
- **A6 Out of hours** (REC-04; LN-2002). Because REC-04 manually reconciled loan LN-2002 at Saturday 15:30; and that is outside normal working hours, the action may have been timed to avoid oversight. Check whether the approver was on shift.
- **A3 No second approver** (REC-04; LN-2002). Because loan LN-2002 was reconciled manually by REC-04 alone, one person could close a loan without anyone checking. Require a second approver for manual reconciliations.

## Control recommendations

- Require a second approver for every manual reconciliation.
- Allow a loan to be marked paid only against a payment reference that exists in the bank or gateway records.
- Separate duties: staff who collect from customers should not reconcile those customers' loans.
- Review manual reconciliations weekly, by approver.
- Hold new lending to a customer until a manual repayment is confirmed by the bank.
