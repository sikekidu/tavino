# FCC Certification or SDoC? A Path Checklist for Importers

Most FCC mistakes we see in sourcing are not test failures. They are path failures: a Bluetooth product offered with only an SDoC report, a plain LED lamp sold with a borrowed FCC ID, or a private-label version that quietly changed the antenna. Decide the authorization path before you pay a deposit, because the path determines whose name is on the grant, what goes on the label, and what a marketplace or customs broker will ask for. Rules below were checked against FCC and eCFR sources on 10 December 2026; this is sourcing guidance, not legal advice.

## Step 1: Is it an intentional radiator?

Ask one question first: does the product intentionally emit radio-frequency energy to communicate or sense? Wi-Fi, Bluetooth/BLE, Zigbee, LoRa, cellular, GPS transmitters, remote-control transmitters, wireless chargers that use RF power transfer, and radar sensors are intentional radiators. Under 47 CFR 15.201(b), intentional radiators generally require **Certification** — testing at an FCC-recognized accredited laboratory and a grant issued by a Telecommunication Certification Body (TCB), with an **FCC ID** on the device. The FCC's equipment authorization guide describes Certification and Supplier's Declaration of Conformity (SDoC) as the two approval procedures (FCC, Equipment Authorization, checked 10 December 2026).

If the product only generates RF energy internally — digital circuitry, a switching power supply, an LED driver, a motor controller — and does not intentionally transmit, it is generally an **unintentional radiator** under Part 15 Subpart B (often called "Part 15B"). Most such devices follow **SDoC** under 47 CFR 15.101 and Part 2 Subpart J: the responsible party has the device tested, keeps the records, labels it, and supplies a compliance information statement. There is no FCC ID and nothing is filed with the FCC in the ordinary SDoC path. Two cautions: some unintentional radiators still require Certification (for example scanning receivers and radar detectors), and a product can need both paths at once — a smart lamp may need Certification for its BLE radio and SDoC for its digital/LED-driver circuitry.

| Question | If yes | Path |
|---|---|---|
| Does it transmit (Wi-Fi/BLE/cellular/remote/RF sensing)? | Intentional radiator, Part 15 Subpart C or another rule part | Certification via TCB; FCC ID required before marketing/import |
| No transmitter, but digital circuits or a power supply? | Unintentional radiator, Part 15 Subpart B | Usually SDoC; US responsible party; no FCC ID |
| Both a radio and digital circuitry? | Hybrid product | Certification for the radio function plus SDoC for the unintentional-radiator part |
| Supplier offers only a CE/RED report for a US wireless product? | Wrong jurisdiction | Do not accept as FCC evidence; ask for the FCC grant or SDoC file |

"Marketing" in FCC rules is broad: it includes importation, advertising, offering for sale, and shipment for sale (47 CFR 2.803). In practice, that means the authorization must exist before the container sails and before the listing goes live — not after the first marketplace compliance request arrives.

## Step 2: Check the FCC ID in the FCC's own database

Never verify an FCC ID from a supplier PDF alone. Use the FCC ID Search at [fcc.gov/oet/ea/fccid](https://www.fcc.gov/oet/ea/fccid), the public face of the Equipment Authorization System (EAS).

1. Copy the FCC ID exactly from the product label photo — not from the quotation or the box artwork.
2. Split it into its two elements: the **grantee code** (three characters if it starts with a letter; five if it starts with a digit 2–9) and the remaining **product code**, per the FCC's own search instructions (checked 10 December 2026).
3. Search, then open the grant detail. Confirm the grantee's legal name, the equipment class/rule part, frequency range, and output power match the product you are buying.
4. Open the exhibits that are public — external photos, label exhibit, user manual, test report summary — and compare them with the supplier's sample: enclosure, antenna type and placement, ports, label wording, model number.
5. Save a dated screenshot or PDF of the grant page in the product file. If the ID returns no record, treat the product as unauthorized until the supplier explains the discrepancy in writing.

A real FCC ID for a different product is still a failed check. The most common version is a module grant used to cover a finished product whose antenna, enclosure, or host circuitry was never evaluated under the module's integration conditions.

## Step 3: Private label and relabeling — whose grant is it?

Putting your brand on a certified product does not automatically transfer the grant. Three situations cover most private-label deals:

- **Same FCC ID, your brand on the box.** Under 47 CFR 2.929(b), a grantee may authorize a second party to manufacture/market the equipment, but the device must bear the FCC Identifier in the grant, and the grantee remains responsible to the Commission. Get that authorization in writing from the grantee — not just from a trading company — and confirm the model and construction are identical to the grant.
- **Your own FCC ID.** A change in the FCC Identifier requires a new certification application under 47 CFR 2.933 (a "change in identification"), even if the hardware is unchanged. This is the clean route when you want the grant in your name, but it needs the original grantee's cooperation and test data.
- **Model or trade-name change only.** A change in model/type number or trade name handled under 47 CFR 2.924 is not a change in identification and does not by itself require a new authorization — but the device must remain electrically identical. A new antenna, RF layout change, higher-power firmware, or different enclosure material can turn a "relabel" into a modification that needs a permissive-change filing or a new grant.

For SDoC products, private labeling is simpler but not automatic: the compliance information statement required by 47 CFR 2.1077 must identify the product and the **responsible party located in the United States** (name, address, and telephone or internet contact). If you import under your own brand, expect to be that responsible party unless another US party has agreed in writing to take the role.

## Step 4: What to ask a lab before you pay for testing

Send the lab a fixed question set so quotations are comparable. We deliberately do not quote competitor fees here; prices move with scope, and a cheap quote that omits a rule part is the expensive one.

- [ ] Which rule parts apply (e.g., 15.247, 15.407, 15.209/15.107 for Subpart B), and is the path Certification, SDoC, or both?
- [ ] Is the test laboratory FCC-recognized and accredited for the scope quoted? (Required for Certification testing.)
- [ ] Which TCB will issue the grant, and who will be the grantee — us or the factory?
- [ ] Does the quote include RF exposure evaluation, antenna documentation, label and manual review, and the US agent-for-service-of-process designation where required?
- [ ] How many samples, in what configuration (worst-case antenna, firmware locked at maximum power), and who supplies production-representative units?
- [ ] What is excluded: retests after a failure, permissive changes, additional models/family grouping, marketplace document packages?
- [ ] What deliverables do we receive: grant, full test reports, SDoC compliance statement draft, label artwork check?

## Common traps with China-based suppliers

- **Invented or mistyped FCC IDs.** The ID looks plausible but returns nothing in EAS, or belongs to an unrelated product. The database check in Step 2 catches this in minutes.
- **Borrowed certificates.** A grant or test report in another company's name, for a similar-looking model, with no written authorization from the grantee. Ask who the grantee is and for the authorization letter.
- **Module-only evidence.** A certified radio module inside an uncertified host, with a different antenna than the module grant allows. Ask for the module integration instructions and evidence the host follows them.
- **"FCC certificate" for an SDoC product.** SDoC has no FCC-issued certificate and no FCC ID. A glossy "FCC certificate" for a non-wireless product usually means the supplier does not understand the path — ask for the test report and the 2.1077 compliance statement instead.
- **Sample drift.** The tested sample differs from production (antenna, shielding, power supply). Lock the bill of materials and label in the purchase contract, and re-check the first production units against the grant photos.

## Before you wire the deposit

- [ ] Path decided in writing: Certification, SDoC, or both, with rule parts named
- [ ] FCC ID verified in EAS against label photos, or SDoC file (test report + US responsible party) in hand
- [ ] Grantee authorization letter if the grant is not in your name
- [ ] Label, manual statements, and model number match the grant/report
- [ ] Contract clause: no RF-affecting change (antenna, layout, firmware power, enclosure) without notice and re-authorization

If a supplier's FCC paperwork does not survive the database check, do not negotiate around it — pause the order. A [Supplier Check](/verify/) can verify the grantee, the authorization letter, and whether the factory you are paying is the factory behind the grant before money moves.

<!-- 待核: Covered List / 禁止实体相关现行限制（47 CFR 2.906(d)、2.907(c) 及 2025-2026 实验室限制）未在本页展开，发布前如需提及须查 FCC 现行名单与规则原文。 -->
