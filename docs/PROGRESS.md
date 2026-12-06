# Project progress

Keep weekly tasks, decisions and budget here. Add the next week when the current week finishes. Add a completed task's commit ID in the following update: a commit cannot contain its own final ID. Use `git show --stat <commit>` to inspect changed files.

Review code together before committing; add failure tests where they verify meaningful risks. At each week end, use a fresh session for an independent code review before calling the milestone complete. A fresh session reduces carryover assumptions but does not guarantee an unbiased review.

## Week 1 — complete (synthetic development gate)

- [x] Build synthetic incidents, evidence tools, mock and Gemini providers, validated reports and failure escalation. **Commits:** `5f20249`, `3876ee2`.
- [x] Evaluate 20 development cases with Gemini 3.1 Flash-Lite: final run 20/20, with no safety rejection; held-out evaluation remains future work. **Commit:** `bc49572`.
- [x] Release v0.1 for learning; the user reported a Free tier. Exact quota, credit eligibility and actual charges remain unverified. **Commit:** `0ef00a3`.

## Week 2 — in progress

- [x] Consolidate weekly tasks, decisions and budget into one progress file. **Commit:** `7244045`.
- [x] Establish weekly fresh-session reviews and risk-focused failure testing. **Commit:** `84aed2a`.
- [x] Add a provider-independent harness for three read-only fixture tools; incomplete evidence or a timeout produces a partial report. **Commit:** `fa728d1`.
- [ ] Finish append-only sessions: replay and durability remain incomplete.
- [x] Save a separate synthetic session file for each API request; failed storage preparation returns a partial report. **Commit:** `bce02e2`.
- [x] Record synthetic tool events and replay validated evidence for a completed attempt; incomplete or failed attempts have no replayed result. **Commit:** `f35a114`.
- [ ] Add context budget and compaction while preserving uncertainty and evidence provenance.
- [x] Add an offline arithmetic check for mandatory input and reserved output; not yet connected to a provider. **Commit:** `cecb78f`.
- [x] Exercise a practice budget gate with supplied counts and a provider spy; oversized input skips the provider. **Commit:** `1da7182`.
- [x] Build Gemini prompt in one variable before generation; real token counting is not yet connected. **Commit:** `6b87beb`.
- [x] Practice counting a captured prompt and rejecting invalid or oversized counts with fake clients. **Commit:** `1c9cc4d`.
- [x] Count the Gemini prompt before generation using an 8,192-token lab budget (1,024 output, 512 margin); return a partial report on over-budget or counting failure. **Commit:** `9b33b3c`.
- [x] Add local reference summary preserving report state, uncertainty and evidence references; reject missing evidence. Not integrated into prompts. **Commit:** `539ad43`.
- [ ] Add versioned runbooks and an offline-tested Claude adapter; prove provider swaps do not change the tools.
- [x] Add two fictional UPI runbook versions and explicit version lookup; investigations do not yet record a selection. **Commit:** pending.
- [ ] Complete integration, failure tests and the Week 2 acceptance gate; release v0.2.

**Latest verification:** 2026-12-07, `.venv312\Scripts\python -m pytest -q`: 47 passed. One synthetic UPI session occupied 2,001 bytes and its reference summary 403 bytes; this is not a token count or a guarantee of savings. Gemini counting and failure handling are tested with fake clients only; no live count or inference was run. Replay does not resume an investigation. Independent reproduction and user understanding remain in progress.

**Current decisions and limits:** The Gemini context gate checks counted prompt text, output reserve and a margin; schema/other overhead and live model behavior remain unverified, so the margin is not a hard guarantee. It adds a network request before generation. The 8,192-token cap is a lab choice, not the model's context limit. Roll back the gate by removing `check_prompt_budget` from the provider. JSONL is a local teaching prototype instead of the roadmap's eventual PostgreSQL event log; it has no transactional or durability guarantee. The ignored session folder grows with each request and contains synthetic evidence only; it has no retention policy. Inline synthetic results replace separate hashed files to reduce complexity; large or real results need a reviewed storage design. Tools read fixtures, no financial actions are authorized, and an unavailable beneficiary outcome remains UNKNOWN. Retry/backoff and remote-call deadlines are not implemented. Roll back session recording by omitting `session_path`.

**Budget:** INR 5,000 initial envelope, INR 10,000 ceiling. The latest 20-case Gemini run recorded 4,589 input and 1,195 output tokens, approximately $0.002940 at then-published paid rates; actual charges and earlier failed-call usage remain unverified. No paid service or live model call was added for Week 2 local session work. Earlier detailed evaluations and decisions remain in Git history; see `git log -- docs/PROGRESS.md docs/BUDGET.md docs/adr` and `evals/`.
