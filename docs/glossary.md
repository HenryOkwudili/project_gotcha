# Glossary

Domain and project terms. Keep the BRD §12 short list consistent with this file.

| Term | Meaning |
|---|---|
| **as_of date** | The single date a detection run treats as "today" for tenure and age calculations; stored with the result so runs are reproducible (FR-013). |
| **Attendance rate** | Percentage (0–100) of expected working days a person was recorded present in the period covered by the payroll file. |
| **Audit log** | Append-only table recording who did what and when (`audit_log`, DEC-012). |
| **Bank code** | Code identifying a Nigerian bank in transfer APIs such as Squad's; required for payouts (FR-003). |
| **Biometric ID** | Identifier of a person's biometric enrolment (fingerprint/face) in the employer's attendance or HR system. |
| **BVN** | Bank Verification Number: 11-digit identifier linking a person's accounts across Nigerian banks. |
| **Classification** | Risk band from the fraud score: `VERIFIED` (< 25), `REVIEW_REQUIRED` (25–49), `HIGH_RISK` (≥ 50). |
| **Combo bonus** | +20 points added when two or more scored rules fire on one record. |
| **Connected component** | In the network graph, a group of records linked directly or indirectly by shared accounts or biometric IDs; a candidate fraud ring. |
| **Data controller / processor** | NDPA roles: the controller decides why and how personal data is processed; the processor processes it on the controller's behalf (Q-009). |
| **DPIA** | Data Protection Impact Assessment, required for high-risk processing under NDPA 2023 (NFR-012). |
| **Employee ref** | The client's own employee identifier from the CSV `id` column (`employees.employee_ref`). |
| **Estimated loss** | Headline estimate of annual cost of flagged records; current formula under review (Q-005). |
| **False positive** | A legitimate record flagged by a rule. |
| **Flagged** | A record whose classification is not `VERIFIED` (FR-021). |
| **Fraud ring** | Several payroll records controlled by the same person or group, usually visible as shared accounts or identities. |
| **Fraud score** | 0–100 number: sum of the weights of triggered rules plus the combo bonus, capped at 100. |
| **Ghost worker** | A payroll record paid for someone who does not exist, has left, retired or died, is a duplicate identity, or does not work for the organisation. |
| **Grade level / step** | Position on a public-service salary structure; determines the legitimate salary band (DR-012). |
| **HR master** | The authoritative staff list held by HR (P8 input). |
| **IPPIS** | Integrated Personnel and Payroll Information System, the Nigerian federal government payroll platform; a likely data source for public-sector clients [ASSUMPTION, Q-001]. |
| **JWKS** | JSON Web Key Set: public keys a Supabase project publishes to verify its access tokens (DEC-008). |
| **Kobo** | 1/100 of a naira; Squad amounts are in kobo. |
| **Lease** | Time-limited claim a job runner holds on an upload; if it expires, another run may take over (DEC-006). |
| **Maker-checker** | Control where the person who prepares or clears an item cannot also approve or release it (DEC-010). |
| **MDA** | Ministry, department or agency of government. |
| **Mock mode** | `MOCK_SQUAD=true`: Squad calls are simulated and no money moves; the default. |
| **NDPA** | Nigeria Data Protection Act 2023. |
| **NIN** | National Identification Number: 11-digit identifier issued by NIMC. |
| **NUBAN** | Nigeria Uniform Bank Account Number: 10-digit account number format. |
| **Payout preview** | Stored, hashed, 15-minute snapshot of who would be paid and how much; required before execution (FR-030). |
| **Precision / recall** | Precision: share of flagged records that are truly ghosts. Recall: share of true ghosts that were flagged. |
| **Red flag** | One rule hit on one record, with rule code, severity, description and masked evidence. |
| **Review status** | Human decision on a record: `OPEN`, `CONFIRMED_GHOST`, `CLEARED`, `ESCALATED`. |
| **RLS** | Row Level Security in Postgres; here enabled on every table with no browser policies (DEC-007). |
| **Rule (DR-xxx)** | A named detection check with ID, code, logic, weight and severity (`detection_rules.md`). |
| **RuleConfig** | Object holding all rule thresholds and weights; stored with each result (NFR-019). |
| **Service-role key** | Supabase secret key that bypasses RLS; used only by the backend. |
| **Squad** | Nigerian payment provider whose payout API (transfer, requery, account lookup) the reference integrates. |
| **Upload** | One submitted payroll file; also serves as the analysis job record. |
