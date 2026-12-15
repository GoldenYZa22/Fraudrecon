# Human-Centred Fraud Defence: a five-layer framework

Golden Ebo · 4 December 2026

## Summary

Fraud rarely succeeds through technology alone. It succeeds through people: a colleague who colludes, a staff phone that leaks protected data, a customer tricked into handing over a selfie video, a password known to too many people. At the Cyber Safe cyber security conference, a point that stayed with me was that most attacks on systems trace back to human error or deliberate human action. Yet most fraud controls watch transactions and ignore the people around them.

Human-Centred Fraud Defence is a five-layer framework that joins the two. Each layer pairs a human safeguard with a technical control: **people, access, process, detection and learning**. Its organising idea is simple: **every technical flag points to a human question, and every human weakness has a technical control.**

The framework draws on investigations in digital lending between 2019 and 2022, and on open-source tools that put its detection layer into practice. It is written for fraud, risk and security teams in fintech and lending, and for anyone designing controls in organisations where staff handle money or customer data.

## Why technology alone fails

Four patterns recur in fintech fraud, and each defeats a control that looks sound on paper.

1. **The control works, but people route around it.** Customer phone numbers were encrypted in the system, yet staff recovered them through caller-ID and related apps on their own phones, which revealed and stored the full number whenever a call connected. The weakness was not the encryption but the gap between company systems and personal devices.
2. **The system trusts a human action without checking it.** A staff member with reconciliation access marked loans as repaid when no money had arrived, and took cash from the customer privately. Every step used legitimate access; only matching approvals against bank records exposed it.
3. **Automation is beaten by human ingenuity.** Fraudsters passed automated selfie checks with a second screen, animated photos, mirrored images or lookalikes, working in bright light to hide the tell-tale signs. Trained human reviewers caught what the software passed.
4. **Accountability dissolves in shared access.** When several people know a password, an activity log cannot say who acted, and investigations stall or wrongly implicate innocent staff.

In each case, the fix needed both a human and a technical element. That is the premise of this framework.

## The five layers

The layers run from prevention to learning. The first three stop fraud from starting; the fourth finds what gets through; the fifth makes the whole system stronger after every case.

- **People** decide whether a scam lands or a concern is raised. Training works best when it uses real cases, and awareness should be tested, not assumed.
- **Access** decides who can act, and whether an action can be traced to one person. Shared logins break both.
- **Process** decides whether one person can complete a fraud alone. Separating duties and requiring evidence for every repayment close the commonest insider routes.
- **Detection** finds what prevention misses. Flags must explain their reasoning, so investigators can test them and staff are treated fairly.
- **Learning** turns each case into better training, stronger rules and shared intelligence, such as blacklists of identifiers used in confirmed fraud.

## Every flag is a human question

A detection system that only says "suspicious" leaves investigators guessing. In this framework, each technical signal comes with the human question it raises and the control that would have prevented it.

| Technical signal | Human question | Control that closes the gap |
| --- | --- | --- |
| Loan marked paid with no matching bank payment | Who approved it, and do they know the customer? | No repayment recorded without a bank reference; second approver for manual entries |
| Sensitive change minutes after a call from an unfamiliar number | Who was on the call, and did the customer ask for the change? | Call-back to the number on record before changing contact or bank details |
| Staff access to accounts outside their own portfolio | Was there a handover, or no reason at all? | Role-based access; regular access reviews |
| Protected numbers appearing in staff call logs | Which devices and apps are staff using to call customers? | Calls placed through a company system that never shows the number |
| Selfie check passed after several failed attempts | Is this the customer, or someone who looks like them? | Retry limits; human review of narrow passes |
| Same photo or device across different applicants | Is one person, or one agent, behind many applications? | Cross-case linking; blacklists of confirmed fraud identifiers |
| Action logged under a shared account | Who was actually at the keyboard? | Personal logins only; password vault with check-out records |
| Customer re-borrows after a disputed repayment | Did the false repayment unlock new credit? | Hold new lending until repayment is confirmed by the bank |

## Four cases in brief

These cases come from digital lending between 2019 and 2022. Details are generalised to protect the organisations and people involved.

**1. The second screen.** Applicants passed automated selfie checks by holding up a photo or video of someone else on another device. Reviewers trained to spot a faint refraction shimmer, unnatural contrast and reflections of the attacker's device caught what the software passed. *Layers: people, detection, learning.* The lesson became training for colleagues, so detection no longer depended on one person.

**2. The caller-ID leak.** Customer phone numbers were protected in the system, but staff calling customers from their own phones found the full numbers revealed and logged by caller-ID apps. *Layers: access, process.* The fix is a calling route that never exposes the number to a personal device.

**3. The false repayment.** A reconciliation officer marked a customer's loans as repaid without any money arriving and took cash from the customer privately. Matching approvals against bank records, then checking the officer's links to the customer, exposed a pattern of night-time manual approvals with no second approver. *Layers: process, detection.* The fix: no repayment without a bank reference, two-person approval, and separating collection from reconciliation.

**4. Fraud intelligence across organisations.** When fraud was high, a lender and a bank's electronic fraud team shared alert handling, social media investigation techniques and reporting practice. They blacklisted identifiers used in confirmed fraud and recorded each case and its resolution for the regulator, while police investigated serious cases independently. *Layers: learning, detection.* What one organisation learns protects the others.

## Synthetic identities and AI-driven account takeover

Two threats show why the layers must work together. A **synthetic identity** is built from real and invented parts: a real BVN with a different date of birth, a phone or device shared across several "customers", a selfie that belongs to someone else. It behaves well at first, then borrows big and disappears (a bust-out), or passes stolen money on (a mule account). **Account takeover** runs the other way: a real customer's account is captured, increasingly with AI help, such as a cloned voice to talk staff into a reset, or a replayed or deepfake selfie video tried against re-verification until one attempt passes.

Identity checks alone miss a synthetic identity that behaves well. Transaction monitoring alone misses who is really behind the account. Each is caught when the two are read together, across all five layers:

| Layer | Synthetic identity | Account takeover |
| --- | --- | --- |
| People | Train reviewers to treat a partial BVN match as more suspicious than a full mismatch | Train support staff to expect cloned voices; never reset contact details on a call alone |
| Access | Link applications on shared BVN, ID, phone, device and photo | Treat a new device after a SIM swap or reset as unverified |
| Process | Grow limits gradually; hold large loans after rapid growth | Hold new beneficiaries and payouts after recovery events; confirm by a channel already on record |
| Detection | Bust-out and pass-through patterns in transaction history | Failed selfie checks then a pass on a new device; transfers far above normal |
| Learning | Blacklist identifiers from confirmed synthetic identities | Feed each takeover's sequence back into rules and training |

The key signal is the sequence, not a single step: a SIM swap on an unknown device, failed selfie checks then a pass, a new beneficiary, and an unusually large transfer, all within an hour.

## Ethics and proportionality

A human-centred approach must protect staff as well as the organisation. Done badly, it becomes surveillance that erodes trust and pushes problems underground.

- **Watch processes, not private lives.** Focus on access, approvals and control gaps at work, never on staff's personal social media or lives outside work, except within a lawful, authorised investigation.
- **A flag is a question, not a verdict.** Every flag should state its reasoning, so it can be checked, challenged and explained. Look for innocent explanations first.
- **Give people the chance to explain** before conclusions are drawn, and involve HR and legal teams in staff investigations.
- **Collect and keep only what is needed**, in line with data protection law, and mask personal data in reports by default.
- **Fix the system, not just the person.** When fraud succeeds, ask which control let one person act alone, and close it, so honest staff are protected from suspicion next time.

## Getting started: ten steps

- [ ] **People:** run one short session on real fraud cases, and tell staff how to raise a concern safely.
- [ ] **People:** test awareness with a simulated scam message, then discuss the results without blame.
- [ ] **Access:** remove every shared login; give each person their own account.
- [ ] **Access:** put privileged passwords in a vault with check-out records, and remove leavers' access on their last day.
- [ ] **Process:** require a second approver for manual repayments, write-offs and changes to bank details.
- [ ] **Process:** separate cash collection from reconciliation.
- [ ] **Detection:** match every repayment against bank or gateway records, and review unmatched ones weekly by approver.
- [ ] **Detection:** add human review for narrow passes on selfie checks and for repeated failed attempts.
- [ ] **Learning:** after each case, record which control failed and update training and rules.
- [ ] **Learning:** share confirmed fraud identifiers with partner organisations, within the law.

## About the author and tools

Golden Ebo is a fraud investigator and digital forensics practitioner, and a member of ISC2 with its Certified in Cybersecurity certification. Between 2019 and 2022 he investigated identity, device and insider fraud in digital lending. Views here are his own, drawn from that fintech work.

The framework is put into practice in **fraudrecon** ([github.com/GoldenYZa22/Fraudrecon](https://github.com/GoldenYZa22/Fraudrecon)), a free, open-source tool that explains every flag. Its detection checks cover evidence reconciliation, insider-fraud timelines, reconciliation audits, synthetic identity and account takeover (reading BVN records and transaction history together), tree-planting claims and energy meters. Its **insider-risk view** applies the access and process layers: it reports the control gaps that let one person act alone, such as shared logins, leavers who keep access, unvaulted admin passwords and one person holding both collection and reconciliation. It then shows which gap each behaviour flag passed through, so the system is fixed before any person is judged. All examples use synthetic data.

A free **[self-assessment](https://goldenyza22.github.io/Fraudrecon/self-assessment.html)** turns this framework into 20 questions across the five layers. Organisations answer Yes, Partly or No, and get a score for each layer and a prioritised fix list. It runs in the browser and stores nothing.

*This framework may be shared and adapted with credit.*
