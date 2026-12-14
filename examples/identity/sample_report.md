# Synthetic identity and account takeover check

11 flag(s) across 5 customer(s).

> Identity details are masked. A flag is a question for a person to answer, not a finding of fraud. Look for innocent explanations first: a new phone, a family member's device, a genuine large purchase.

## Customers to review

| Customer | Score | Flags |
| --- | ---: | --- |
| C-106 | 100 | K1 Recovery then payout, K2 Biometric retries on a new device, K3 Unusual outflow |
| C-102 | 85 | S1 Identity does not match BVN, S3 New identity, S4 Bust-out |
| C-103 | 65 | S1 Identity does not match BVN, S2 Shared identifiers |
| C-104 | 65 | S2 Shared identifiers, S5 Pass-through |
| C-105 | 65 | S1 Identity does not match BVN, S2 Shared identifiers |

## Flags

- **S1 Identity does not match BVN** (C-102): Because the declared date of birth does not match the BVN record; and the name and phone do match, real and invented details may have been combined into one identity. Verify the person against the BVN holder.
- **S3 New identity** (C-102): Because the BVN was enrolled on 2026-01-24 (40 days before the application), the identity has little history to confirm it. Apply lower limits and extra checks.
- **S4 Bust-out** (C-102, 2026-05-10 09:00): Because 2 earlier repayments were made on time on loans of up to 15,000; and a new loan of 150,000 was then disbursed; and 148,000 left the account within 48 hours, with no repayment since, trust may have been built in order to borrow and disappear. Review how the limit grew.
- **S1 Identity does not match BVN** (C-103): Because the declared name, date of birth and phone do not match the BVN record, someone may be using another person's BVN. Verify the person against the BVN holder.
- **S2 Shared identifiers** (C-103, C-104, C-105): Because the same device (****77) is used by 3 customers (C-103, C-104, C-105); and they give 3 different names, one person or group may be behind several identities. Review the applications together.
- **S5 Pass-through** (C-104, 2026-04-14 08:05): Because 150,000 came in from 4 different senders within a day; and 140,000 (93%) went out again within a day, the account may be used to pass on stolen money (a mule account). Review the senders and receivers.
- **S2 Shared identifiers** (C-104, C-105): Because the same selfie (****09) is used by 2 customers (C-104, C-105); and they give 2 different names, one person or group may be behind several identities. Review the applications together.
- **S1 Identity does not match BVN** (C-105): Because BVN *********99 was not found in the BVN records, the identity may be invented. Confirm the BVN before approval.
- **K1 Recovery then payout** (C-106, 2026-05-02 02:10): Because a SIM swap was made from a device not used before (****X1); and 2 payout step(s) followed within 15 minutes; and 450,000 was transferred out, the account may have been taken over. Contact the customer through a channel already on record.
- **K2 Biometric retries on a new device** (C-106, 2026-05-02 02:19): Because 2 selfie checks failed on a device not used before (****X1); and a later attempt on the same device passed, a replayed video, deepfake or lookalike may have been used. Send the attempts to a person for review.
- **K3 Unusual outflow** (C-106, 2026-05-02 02:31): Because 450,000 was transferred out; and this is 21 times the customer's usual transfer of 21,000; and it came from a device not used before, the transfer may not be the customer's. Confirm it with them through a channel already on record.

## Controls that would close these gaps

| Rule | Control |
| --- | --- |
| K1 Recovery then payout | After a reset or contact change, delay new beneficiaries and payouts, and confirm by a channel already on record. |
| K2 Biometric retries on a new device | Cap selfie retries, require liveness checks, and send repeated attempts on new devices to a person. |
| K3 Unusual outflow | Confirm unusually large transfers with the customer through a channel already on record. |
| S1 Identity does not match BVN | Verify identity against the BVN record before approval; refer partial matches to a person. |
| S2 Shared identifiers | Link applications on shared BVN, ID, phone, device and photo before approval. |
| S3 New identity | Apply lower limits and more checks to newly enrolled identities. |
| S4 Bust-out | Raise limits gradually, and hold large new loans for review after rapid growth. |
| S5 Pass-through | Hold outbound transfers that follow many inbound ones, and report suspected mule accounts. |
