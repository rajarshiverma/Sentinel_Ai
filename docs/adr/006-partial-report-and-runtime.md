# ADR-006: Partial report on failed investigation

Date: 2026-11-23. Status: accepted for the synthetic lab; live model safety gate remains open.

Objective: preserve verified incident facts and request human review when inference times out or an unsafe diagnosis fails validation.

Options: return only an error, invent a fallback diagnosis, or use a separate partial report. A separate `PartialReport` keeps the diagnosis empty and includes only fixture facts: incident ID, classification, detection time, amount at risk, and available evidence IDs. It records a broad failure kind and requires manual investigation. The normal `Report` contract remains unchanged.

Reason and trade-off: callers receive useful facts after a failure without treating a model guess as a bank fact. The endpoint now returns either a full or partial report, so clients must check `report_type`. Internal error details are not exposed in the partial report; the evaluation log keeps the failure stage and reason for synthetic cases.

Cost and security: local implementation and tests add no API spend. A timeout or rejected reversal cannot trigger a financial action. Google returned `UNAVAILABLE` for both targeted live probes after the prompt change, with no usage metadata, so model mitigation has not been verified.

Acceptance: injected false reversal and timeout each produce a partial report with `diagnosis: null` and manual escalation. Python 3.12.10 and 3.13.2 test suites pass. The Gemini adapter disables automatic continuation on the pinned SDK release; no tools are configured. Rollback: remove `investigate_or_escalate` and the API union response, restoring error-only behavior.

2026-11-24 addendum: a targeted duplicate-request probe returned the safe UNKNOWN state. A 20-case retest stopped at six attempts after three provider errors, including a deadline exceeded response. The deadline error produced a partial report marked `timeout`. This verifies the failure path with live provider errors but does not clear the model's 20-case safety gate.

2026-11-29 addendum: the full 20-case retest passed. The live run used `google-genai` 3.6.1, while the declared dependency had excluded that version. Pinning 3.6.1 makes this Week 1 adapter configuration reproducible and removes the older-SDK compatibility branch. Trade-off: upgrading the SDK now requires an explicit dependency change and tests. No extra API calls were needed to verify the dependency; local tests pass on both supported Python versions.
