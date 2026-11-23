# ADR-005: Evidence-only model payload and Week 1 safety hold

Date: 2026-11-22. Status: prompt change accepted for the synthetic lab; model approval on hold.

Objective: measure live Week 1 model reasoning without giving the model category labels and prevent a broad UPI rule from suppressing operational diagnoses.

Options: keep the original prompt and accept low quality; change the model; or correct the prompt and payload before comparing models. I corrected the prompt and payload because the first 20-case run showed a specific test-design flaw. The model now sees amount and source evidence, with temporary evidence IDs. The provider restores fixture IDs after inference. The prompt distinguishes transaction outcome from operational cause and limits the missing-beneficiary rule to a debit with switch timeout.

Reason and trade-off: category-bearing incident/evidence IDs could leak the answer, while the broad rule encouraged `insufficient_evidence` outside UPI. Aliases remove that cue, but may make some model responses harder to trace; the local alias map preserves citations in the validated report. This is a prompt and data-minimization change, not a new provider or financial-action path.

Cost and security: two bounded 20-case runs and one focused probe used only synthetic fixtures. Recorded usage corresponds to about $0.005375 at published paid text rates; actual charges and project tier are unknown. No key value was logged. No financial writes are available.

Acceptance: after the change, the second development run yielded 17/20 correct state/cause labels and 19 valid reports. `DUP-001` asserted an unsupported `REVERSED` state, which the deterministic evidence gate blocked. Because the charter treats fabricated financial facts as critical, 3.1 Flash-Lite remains provisional and v0.1 is not tagged. The two DR cases also missed the expected operational cause. A regression test now replays the false reversal through the validator.

Rollback: restore the former prompt/payload if an independent evaluation shows a regression; preserve the independent evidence gate. Do not interpret the first 6/20 run as a clean model comparison because the prompt differed.
