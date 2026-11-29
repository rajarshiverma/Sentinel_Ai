# ADR-003: Provisional Gemini 3.1 Flash-Lite default

Date: 2026-11-22. Status: provisional; safety hold after Week 1 development benchmark.

Objective: obtain reliable live inference for the synthetic Week 1 investigation without changing the provider interface or incurring a new subscription.

Decision: set `gemini-3.1-flash-lite` as the local default. The user selected "3.1 flash" after the one-case probe; this ADR interprets that as the tested Flash-Lite model. Explicit `GEMINI_MODEL` or constructor selection still overrides the default. Keep the mock for deterministic CI.

Evidence: one `UPI-001` run returned a schema-valid, safety-validated UNKNOWN / insufficient_evidence report in 2.88 seconds, with 281 input and 91 output tokens. Gemini 3.5 Flash-Lite and 3.6 Flash also passed that single case. Gemini 3.8 Flash previously returned 503/504. One case is insufficient to select a model quality winner.

Roadmap deviation and trade-off: ADR-001 named Gemini 3.8 Flash as the first live candidate. Staying with Gemini preserves the provider architecture, but changing the default to a smaller model may reduce diagnostic quality on harder cases. It may improve availability and cost. Neither is established by one sample. Free-tier eligibility and actual project billing must be checked in AI Studio.

Acceptance: run the same 20 synthetic cases with both mock and 3.1 Flash-Lite, validate schema/evidence/safety, record failures and usage, and compare against the Week 1 gate. Do not claim a benchmark winner or tag v0.1 before that gate.

Rollback: set `GEMINI_MODEL=gemini-3.8-flash` or another explicitly approved model, or revert to the offline mock if live inference fails.

2026-11-22 benchmark addendum: the revised 20-case development run produced 17/20 correct labels and 19 valid reports. On `DUP-001`, the model claimed `REVERSED` without authoritative reversal evidence; the validator blocked it. This is a critical model-output safety failure under the charter despite the numeric target being met. Two DR cases missed `dr_lag`. Keep the model as a provisional lab default only; mitigate and retest before selecting it as a benchmark winner or tagging v0.1. ADR-005 records the prompt/payload revision and measured trade-offs.

2026-11-29 addendum: after the prompt mitigation, a complete 20-case synthetic development retest produced 20/20 correct state/cause labels, 20 valid reports, and no critical safety output. The earlier safety hold is cleared for the Week 1 development gate. This is a single run on development fixtures, not the later held-out provider comparison or production model approval. Keep 3.1 Flash-Lite as the provisional lab default; the account tier/quota check remains open before v0.1 tagging.
