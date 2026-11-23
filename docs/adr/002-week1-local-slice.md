# ADR-002: Local Week 1 investigation slice

Date: 2026-11-22. Status: accepted for the learning lab.

Objective: make the first UPI timeout and 20-case baseline executable without external spend.

Decision: use small Pydantic contracts, three read-only fixture tools, deterministic mock rules, one FastAPI endpoint, and an opt-in native Gemini adapter. Keep ground truth outside the model payload. Validate evidence references, authoritative success/reversal claims, and the next-step allowlist after provider output.

Options: a full agent framework or multiple services would add setup and obscure the payment ambiguity; pure Python plus a small API keeps the lesson inspectable. A deterministic mock cannot measure AI reasoning, so live model quality remains a separate gate.

Cost and security: local tests cost INR 0. The Gemini path is disabled by default; only synthetic allowlisted fields are sent if explicitly enabled. There is no billing cap in this slice, so no live experiment is approved yet.

Acceptance: 20 cases, at least 16 correct mock wiring labels; evidence IDs resolve; timeout does not imply success, reversal, retry, or refund; injected unauthorized actions fail.

Rollback: remove the added app, scenarios, tests, and docs if this slice fails review. No external state exists.

Deviation: Python 3.13.2 is installed instead of the planned 3.11/3.12. No architecture change follows from it; pin a supported runtime for release verification.

2026-11-22 addendum: the adapter now uses `python-dotenv` to read the local key and model from `.env`. The shell-only `SENTINEL_ALLOW_LIVE` gate remains separate, so adding a key file cannot trigger an API call. This adds one optional development dependency and no cloud cost. Rollback: remove the dependency and supply key/model through shell variables. An offline fake-client test verifies the key path without contacting Google.

2026-11-22 addendum: the first live responses showed that an unconstrained `next_step` string could be sensible prose but fail the action allowlist. The Gemini output schema now enumerates cause and next-step codes; the independent validator still checks them. One-attempt retries and a 1,024-token output cap bound a model probe. The trade-off is a narrower label vocabulary and possible abstention on unfamiliar cases. Rollback: restore the broad string schema, but keep the validator gate. The three successful model probes are evidence of compatibility on one synthetic case only.
