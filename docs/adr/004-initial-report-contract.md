# ADR-004: Evidence-bound initial incident summary

Date: 2026-11-22. Status: accepted for Week 1 synthetic lab.

Objective: implement the roadmap's incident reporting contract without inventing facts absent from the first UPI case.

Decision: the Week 1 report is explicitly an `initial_summary`. It records classification, source and UTC time, services and channels when known, amounts in paise, transaction state, cited timeline, cause status, action status, operational and compliance fields, and a generated `missing_facts` list. The diagnosis provider supplies only a diagnosis; the report builder supplies money, provenance, and status. Unknown impact, confirmed loss, deadlines, owners, and policy decisions remain null. Other report types will be distinct contracts when their evidence and workflow exist.

Alternatives: a short prose summary would be easier to display but harder to validate; filling every field with guesses would misrepresent the incident. A single large regulatory report now would encode policy before approval.

Cost and security: local tests only, INR 0 additional API spend. No change to provider routing or model payload. The report cannot attach a positive confirmed loss to an UNKNOWN transaction outcome, cannot promote an unconfirmed cause, and requires timeline IDs to match cited evidence.

Acceptance: `UPI-001` reports UNKNOWN, 250,000 paise at risk, no confirmed loss or filing deadline, and explicit missing facts. Reject invented confirmed loss and broken evidence references. Rollback: restore the former short Report contract and endpoint response if downstream consumers cannot use this version.

Limit: the fixtures still lack deterministic customer-count, affected-amount, reconciliation-backlog, and policy queries. Those fields stay unknown until source tools exist.
