# KYC and Investigation Framework

Golden Ebo · 5 December 2026

## Summary

This framework treats know-your-customer (KYC) checks and fraud investigations as one process: every check a lender or fintech makes, from onboarding to a field visit, tells it what risk is present, and that risk decides what happens next. Every finding is consistent, evidenced, fair and checked before it is used.

It draws on field investigation and quality control practice in digital lending between 2019 and 2022, generalised and extended. Field teams then verified addresses, workplaces and contacts, recorded structured outcomes, and had each report checked by a supervisor. This framework keeps that discipline and adds what experience showed was missing:

- **Graded evidence**, so a finding states how strong its proof is, not only what was found.
- **Explainable conclusions**, written as premises and a conclusion that a reviewer can test.
- **Digital evidence and chain of custody**, alongside photos and site visits.
- **A scored quality control checklist**, replacing a simple pass or fail.
- **A learning loop**, so each case records which control failed and feeds detection rules and training.
- **Safeguards** for customers, staff under investigation and field investigators themselves.

It complements the Human-Centred Fraud Defence framework and SHIELD-UK, and its structured outcomes can be checked automatically with the open-source fraudrecon tool. Views are the author's own.

## Principles

1. **Record what is real.** Every field is filled from what was actually seen, heard or checked. "Not checked" is a valid answer; a guess is not.
2. **Consistency.** The structured answers and the written summary must agree. A report that says "customer met at home" with the home marked "not visited" fails quality control.
3. **A flag is a question, not a verdict.** Investigators look for innocent explanations first, and record them.
4. **Proportionality.** Investigate only what the case needs, collect only the personal data the case needs, and keep it only as long as needed.
5. **Consent and dignity.** Customers are told who the investigator is and why they are there. Photos of people are taken only with consent.
6. **Safety first.** No investigator enters a situation they judge unsafe; a visit can always be abandoned and recorded as such.
7. **Independence.** The person who quality-checks a case did not investigate it, and staff are never investigated by someone they report to.
8. **Fix the system.** Every confirmed case names the control that failed, so the next case is less likely.

## Case lifecycle

Cases come from five sources: detection rules, onboarding calls, customer service and social media, collections, and staff or tip-offs. A case that fails quality control goes back to the investigator with reasons; a closed case records which control failed, and that lesson updates the rules and training that raise future cases.

| Status | Meaning | Target |
| --- | --- | --- |
| Assigned | Case triaged and given to an investigator | Within 1 working day of being raised |
| In progress | Investigation under way | Started within 1 day of assignment |
| Investigated | Fieldwork done; report and quality control outstanding | Fieldwork within 2 days |
| Returned | Quality control found gaps | Resubmitted within 1 day |
| Closed | Report passed quality control | Within 3 working days overall |
| On hold | Paused for a recorded reason, such as a police request | Reviewed weekly |

## Case types

Every closed case is given one type and one sub-type, so patterns can be counted and the right control fixed. Types are grouped by who caused the loss, because that decides the fix: insider cases need access and process controls, customer cases need onboarding and detection controls, and credit cases are not fraud at all.

| Group | Sub-type | What it looks like | Control usually at fault |
| --- | --- | --- | --- |
| A. Insider | Collusion with a customer | Staff mark loans repaid without money, or approve known bad applications | Separation of duties; second approver |
| A. Insider | Abuse of position | Staff misuse access for personal gain, such as false refunds or fake trades | Access reviews; reconciliation audit |
| A. Insider | Shared or misused credentials | One staff login used by others, or a sales ID used by someone else | Personal logins; password vault |
| A. Insider | Data leak | Customer data passed outside, including through personal phones and apps | Calling route that hides numbers; data loss controls |
| B. Customer or third party | False application | Fake or altered details, or an application made in someone else's name | Identity verification; field verification |
| B. Customer or third party | Synthetic identity | Real and invented details combined into one identity | Identity depth scoring; linking shared identifiers |
| B. Customer or third party | Account takeover | A genuine account captured, often after a SIM swap or reset | Recovery holds; device checks |
| B. Customer or third party | Cash-out (encashment) | Credit or goods turned into cash through a merchant, agent or middleman | Merchant monitoring; sales channel checks |
| B. Customer or third party | Scam victim | The customer was deceived into borrowing or paying | Customer warnings; genuine-channels register |
| B. Customer or third party | External attack | Systems or staff targeted from outside, such as phishing | Security controls; staff training |
| C. Credit risk (not fraud) | Over-borrowing | Several loans across lenders beyond the ability to repay | Affordability checks |
| C. Credit risk (not fraud) | Hardship | Job loss, illness or other genuine inability to pay | Forbearance; support referral |
| None | No issue found | The concern was not confirmed | None: record why the case was raised |

Classifying a case as credit risk or no issue is a valid and important outcome. It protects genuine customers from being treated as fraudsters.

## Verification standard

Each check has a fixed set of outcomes. Fixed outcomes make cases comparable, let quality control test consistency, and let a tool such as fraudrecon reconcile field findings with what the applicant declared.

| Check | Outcomes | Risk it reveals | Rule |
| --- | --- | --- | --- |
| Phone contact | Answered; switched off; out of service; busy; no answer | Unreachable customer: default or false contact details | Only "answered" may be followed by details of the conversation |
| Who answered | Customer; relative; friend; colleague; housemate; stranger; other | Stranger or evasive answer: identity misuse, account takeover or application made for someone else | If not the customer: ask whether the customer is nearby, the caller's relationship, and how they have the phone. "Other" needs a note |
| Met customer | Yes; no | Customer avoids contact: identity cannot be confirmed in person | "Yes" means met in person |
| Meeting place | Home; workplace; other; none | Meeting away from declared places: details may be false | "None" if not met; "other" needs a note |
| Home address exists | Confirmed online and on site; online only; not found; not visited | Online only or not found: fake address, synthetic or false identity | "Online only" means the map shows it but it could not be found on the ground |
| Home address matches | Correct; incorrect; not visited | Wrong building type or unknown locally: false application | Incorrect includes a different type of building, such as a shop or hospital, or no one nearby knows it |
| Customer lives there | Yes; used to; no; unable to confirm | Never lived there: false application; moved away: contact and recovery risk | "Yes" needs confirmation from the customer or someone who knows them |
| Workplace exists | Confirmed online and on site; online only; not found; not visited | Fake workplace: income and affordability misrepresented | As for home |
| Workplace matches | Correct; incorrect; not visited | Mismatch: false employment details | As for home |
| Customer works there | Yes; used to; no; unable to confirm | Never worked there: income fraud; resigned: credit risk from lost income | Confirm with HR first; if none, with staff on site |
| Repayment | Repaid in full; part repaid; not repaid | Claimed but unmatched repayment: insider collusion or false repayment | Record the amount and the payment reference |
| Reason not paid | Already paid; forgot; did not know how; unreachable; hardship; disputes the debt; other | Hardship: credit risk, not fraud; "already paid" with no record: possible collusion | "Other" needs a note |

**Consistency rules** quality control checks automatically:

- A phone outcome other than "answered" means no conversation details.
- "Not visited" for an address means no answer to "lives there" or "works there" other than "unable to confirm".
- "Repaid" needs an amount above zero and a payment reference that can be matched to bank records.
- Every "other" has a note.

### From checks to a KYC risk rating

The outcomes combine into a risk rating that decides the next step. The rating states which outcomes led to it, so it can be explained to the customer, a reviewer or a regulator.

| Rating | Typical outcomes | Next step |
| --- | --- | --- |
| Low | Customer reached and met; home and workplace confirmed online and on site; details match | Standard due diligence; normal limits |
| Medium | One address "online only" or "unable to confirm"; customer used to live or work there; answered by a relative | Enhanced due diligence: extra documents, a further call or visit, lower limits |
| High | Address not found or wrong building type; never lived or worked there; stranger answers; claimed repayment with no bank record | Open an investigation; hold further credit; refer suspected fraud |

A high rating opens an investigation; it is not a finding of fraud. Medium ratings are reviewed, not refused automatically, because genuine customers move, change jobs and share phones.

## Evidence standard

Every finding states its evidence and how strong it is.

**Field photos.** For each address visited:

1. A map screenshot showing the destination and nearby landmarks, such as a bank, school or hospital.
2. A photo of the street name sign.
3. A clear photo of the building number, or at least two photos of the whole building if there is no number.
4. A photo of the customer only if met in person, told the purpose, and they agree. Refusal is recorded, never overridden.

Photos keep their original files and metadata (time and location), are never edited, and are stored in the case folder.

**Digital evidence.** Call logs, system audit logs, device and location data, payment records and screenshots are exported from the source system where possible, with the export time and who made it. A screenshot alone is weaker than an exported record.

**Evidence grades.**

| Grade | Meaning | Example |
| --- | --- | --- |
| A | Independent record that confirms the finding | Bank statement shows no payment arrived |
| B | Direct observation by the investigator | Building is a shop, not a home |
| C | Statement from someone who knows the subject | Neighbour says the customer moved away |
| D | Unverified claim or single screenshot | Customer says they paid by transfer |

A finding of fraud should rest on at least one grade A or B item. Findings resting only on C or D are recorded as "concern not confirmed".

**Chain of custody.** Each item records who collected it, when, from where, and every person who handled it after. Evidence that may go to police or a court is copied, hashed and stored read-only.

## Report and quality control

**The written summary** answers five questions in plain language:

1. What was the concern, and where did it come from?
2. What was checked, and how (route taken, who was spoken to, what was seen)?
3. What did the customer or other people say?
4. If fraud is found: what happened, how, and why was it possible? If not: what explains the concern?
5. Conclusion, written as premises and a conclusion: "Because …, the case is …".

The report also records what evidence is missing and why, the investigator's costs, and anything that would improve the next investigation.

**Quality control.** A supervisor who did not investigate the case scores it. A case closes at 80 or above with no critical failure; otherwise it goes back with the reasons.

| Check | Points | Critical? |
| --- | --: | --- |
| All required fields complete; every "other" has a note | 15 | No |
| Structured answers consistent with each other and the summary | 20 | Yes |
| Required photos present, unedited, with metadata | 15 | No |
| Each finding has its evidence grade; any fraud finding rests on grade A or B | 20 | Yes |
| Conclusion written as premises and conclusion; innocent explanations considered | 10 | No |
| Repayment amount and reference match bank records | 10 | Yes, if repayment is claimed |
| Time limits met, or delay explained | 5 | No |
| Consent recorded for any photo of a person; data kept to what the case needs | 5 | Yes |

Quality control results are tracked by investigator over time, for coaching rather than blame.

## Safeguards, measures and learning

**Safeguards**

- **Investigator safety.** Visits are logged before they start, risky locations are visited in pairs or in daylight, and a visit can always be abandoned and recorded as such.
- **Customer fairness.** Investigators identify themselves, never threaten, and record the customer's account in their own words. Customers can complain about an investigation.
- **Staff under investigation.** HR and legal are involved, the staff member can respond before conclusions, and investigations look at work processes and access, not private lives, except within a lawful, authorised investigation.
- **Data protection.** Personal data is limited to the case, stored securely, masked in management reports, and deleted on schedule.
- **Police and regulators.** Serious cases are referred; the organisation's investigation never interferes with a police investigation.

**Measures**

| Measure | Why it matters |
| --- | --- |
| Cases closed within time limits | Speed limits further loss |
| Share of cases passing quality control first time | Report quality |
| Confirmed fraud by case type and source | Where fraud comes from, and which sources find it |
| Share of findings resting on grade A or B evidence | Strength of conclusions |
| Recovered amounts | Financial impact |
| Complaints about investigations | Fairness |

**Learning loop.** Each confirmed case records the control that failed (identity, access, process, detection or training). Each month, the totals are reviewed with the risk team: rules are updated, training uses the new cases (anonymised), and confirmed identifiers are shared with industry fraud databases where lawful.
