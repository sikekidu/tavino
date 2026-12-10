## Payment Verification SOP: Lock the Account Before You Wire

Most supplier payment fraud is not a hacked bank. It is a changed account number in an email thread — a real invoice, a real order, and beneficiary details quietly replaced. The defense is procedural, not technical: fix the receiving account in the contract, treat every change as hostile until verified out of band, and make sure no single person can move money alone.

**1. Lock the account in the contract.** Put the beneficiary details in the signed purchase contract or proforma invoice, and add a change-control clause. Copy-ready wording:

> "Payment shall be made only to the beneficiary account specified in Schedule [X] of this contract. The Supplier shall not change the beneficiary bank, account name, or account number except by a written amendment signed by both parties. Any instruction to pay a different account received by email, messaging app, or unsigned document is void, and the Buyer shall disregard it. The Supplier acknowledges that payment to the Schedule [X] account discharges the Buyer's payment obligation in full."

Fill Schedule X with the full beneficiary name (matching the supplier's legal name), bank name, account number, and SWIFT/BIC or routing details. If the beneficiary name does not match the contracting company — a personal account, an unrelated trading company — resolve that before the first payment, not after.

**2. Any change triggers a callback to a known number.** If an email announces new bank details — however urgent, however familiar the thread looks — stop. Call the supplier contact on the number from your original records (the signed contract, the business card from the factory visit, the number you used before this order), never a number in the message requesting the change. Confirm verbally with a person you recognize, then require the signed amendment the contract calls for. Email headers and look-alike domains are cheap; a voice on a known number is the control.

**3. Two-person approval.** The person who prepares a payment must not be the person who releases it. For a small team, this can be as simple as: one person enters beneficiary details from the contract schedule, a second person compares them character by character against the schedule and the callback record before approving in the banking app. Beneficiary changes in your banking system should require the same dual control as the payment itself.

**4. Small test transfer first.** For a first payment to any new account — new supplier, or a verified account change — send a small test amount first, confirm receipt with the supplier through the known channel (ask them to state the exact amount received), and only then release the balance. Agree in advance who bears the extra transfer fee; it is trivial against a diverted deposit.

**5. The first hour after a suspected fraud.** Speed decides recovery: funds still sitting in the receiving account can sometimes be frozen; funds moved onward usually cannot. FBI guidance for business email compromise puts the bank first — contact your financial institution immediately and request a recall of the funds (FBI/IC3, checked 10 December 2026). In order:

- [ ] Call your bank's fraud line now. State clearly that the transfer was induced by fraud, request an urgent wire recall (for international wires, a SWIFT recall), and ask what indemnity documents the bank needs. Note the case number and the name of the person you spoke to.
- [ ] Call the real supplier on the known number. Confirm whether they sent the instruction, and warn them their mailbox or identity may be compromised.
- [ ] File a complaint at **ic3.gov** (FBI Internet Crime Complaint Center) with full transaction details — dates, amounts, sending and receiving banks, account numbers, and the fraudulent messages. IC3's Recovery Asset Team works with banks to freeze fraudulent transfers, and it can only act on what you report.
- [ ] Preserve evidence before cleaning up: export the original emails with full headers, save message threads, invoices (real and fake), bank confirmations, and call notes. Do not delete the mailbox or let IT wipe it before evidence is captured.
- [ ] Notify your insurer and, where the amount warrants it, local law enforcement and counsel. Check whether other pending payments were given the same false details.

Write this SOP into your purchasing routine while nothing is wrong. In the first hour of an incident, nobody invents a good procedure — they follow the one that already exists.
