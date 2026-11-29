# ADR-007: Week 1 synthetic v0.1 release with quota check deferred

Date: 2026-11-29. Status: accepted by project owner for the learning lab.

Objective: finish the Week 1 learning milestone after a complete, safe 20-case development retest.

Decision: tag v0.1 as a synthetic development baseline. The project owner reports a Free-tier Gemini API project and chose to continue without a paid upgrade. Record the exact AI Studio quota, credit eligibility, and historical billing check as deferred rather than claiming they were verified.

Options and reason: waiting for account screenshots would close the checklist literally but would delay a code milestone whose quality and safety gates have passed. Proceeding with a documented exception allows Week 2 learning. The key's successful calls prove access, not billing or future availability; the evaluation runner still caps calls, wall time, and recorded paid-rate equivalent, and failed investigations escalate without a diagnosis.

Cost and security: no paid account setup, real data, financial writes, or external publication. The 20-case retest used 4,589 input and 1,195 output tokens, about $0.002940 at published paid text rates; actual charge remains unverified. Quota uncertainty may cause throttling or temporary unavailability. Do not infer production suitability from this tag.

Acceptance: 20/20 valid reports and correct state/cause labels, zero critical safety outputs in the complete retest, 17/17 tests on Python 3.12.10 and 3.13.2, and 20/20 mock wiring labels. The case record and development fixture are committed. Rollback: remove the local v0.1 tag if the recorded gate is found invalid; retain the commits and evidence for review. Revisit account tier/quota before any paid experiment or provider change.
