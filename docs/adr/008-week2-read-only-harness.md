# ADR-008: Week 2 read-only harness entry point

Date: 2026-12-01. Status: accepted for the first Week 2 synthetic slice.

Objective: make the three read-only evidence tools part of the investigation path before a provider is called.

Decision: add one small harness function that reads ledger, switch, and log evidence in that order, validates each record and source, checks that the synthetic fixture snapshot is complete, then calls the existing diagnosis validator. The API uses this harness. A failed tool read returns the existing partial report and manual escalation without calling a provider.

Options and reason: leaving tools unused would not teach agent control; letting the model choose files or queries would widen its authority. This fixed three-read path makes call order and failure handling visible. The current tools filter evidence already stored in a synthetic incident, so this is a control-flow exercise, not yet independent bank data retrieval.

Cost and security: local mock only, no model call or paid spend. The harness cannot write money or accept evidence from an unexpected source. The strict completeness check may reject a future incident with new evidence sources; extend the allowlist deliberately when that work is scheduled.

Acceptance: UPI-001 calls the three tools before the provider, tool timeout and missing evidence produce a partial report, and all 20 mock case labels remain correct. Python 3.12 tests: 21 passed. One local 20-case run measured p50 0.039 ms, p95 0.086 ms, and 60 tool reads; this is local wiring latency, not live inference. Rollback: point the API back to `investigate_or_escalate` and remove the harness module if the tool boundary fails review.

Next: append-only session events, then bounded context and versioned runbooks; a Claude adapter will be tested offline before any separate live budget decision.
