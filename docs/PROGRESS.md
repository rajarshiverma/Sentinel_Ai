# Project progress

Keep weekly tasks, decisions and budget here. Add the next week when the current week finishes. Add a completed task's commit ID in the following update: a commit cannot contain its own final ID. Use `git show --stat <commit>` to inspect changed files.

Review code together before committing; add failure tests where they verify meaningful risks. At each week end, use a fresh session for an independent code review before calling the milestone complete. A fresh session reduces carryover assumptions but does not guarantee an unbiased review.

## Week 1 — complete (synthetic development gate)

- [x] Build synthetic incidents, evidence tools, mock and Gemini providers, validated reports and failure escalation. **Commits:** `5f20249`, `3876ee2`.
- [x] Evaluate 20 development cases with Gemini 3.1 Flash-Lite: final run 20/20, with no safety rejection; held-out evaluation remains future work. **Commit:** `bc49572`.
- [x] Release v0.1 for learning; the user reported a Free tier. Exact quota, credit eligibility and actual charges remain unverified. **Commit:** `0ef00a3`.

## Week 2 — in progress

- [x] **Harness:** three read-only fixture tools, partial reports on failure. Commit: `fa728d1`.
- [x] **Sessions (local exercise):** tool events, API logging and recorded tool/runbook replay implemented. Replay does not restart investigations; durable worker recovery is Week 4. Commits: `f35a114`, `bce02e2`, `1a23d55`.
- [ ] **Context budget and compaction:** Gemini budget gate and offline follow-up flow implemented; live provider follow-up integration and real token counting remain. Commits: `cecb78f`, `1da7182`, `6b87beb`, `1c9cc4d`, `9b33b3c`, `539ad43`, `f968f65`; offline flow pending commit.
- [x] **Runbooks and provider swap (offline):** UPI investigations record a selected runbook snapshot; fake Claude and Grok clients use the same tools, and unsupported SUCCESS is rejected. Live behavior remains unverified. Commits: `938e754`, `4f242a4`, `aa9e190`, `ab791da`, `1806915`.
- [ ] **Integration and review:** verify Week 2 acceptance tests, conduct a fresh-session review, then release v0.2.

Project documentation and review workflow: `7244045`, `84aed2a`, `3b6caa3`.

**Latest verification:** 2026-12-08, `.venv312\Scripts\python -m pytest -q`: 74 passed, one OpenTelemetry deprecation warning. Offline follow-up tests retain evidence and UNKNOWN, omit oversized optional history, and reject unsupported SUCCESS, changed evidence, mismatched runbooks or a different session. In 100 local builds, median was 0.159 ms and p95 0.264 ms with a character counter, not a real tokenizer. No live count or inference was run. Replay does not resume an investigation. Independent reproduction and user understanding remain in progress.

**Current decisions and limits:** Grok is an explicit user-requested addition to the Week 2 provider plan; no fallback or API spend is enabled. Both new adapters require a model ID, explicit live opt-in, unchanged synthetic fixtures, and separately installed SDKs. Their counting margins do not guarantee schema/framing overhead; provider behavior and available quota are unverified. Runbook snapshots are recorded for synthetic UPI timeout investigations as reference guidance; they are not sent to the provider and cannot authorize actions. Snapshots aid reproducibility but JSONL is not tamper-proof. Roll back selection in the harness if needed. The Gemini context gate checks counted prompt text, output reserve and a margin; schema/other overhead and live model behavior remain unverified, so the margin is not a hard guarantee. It adds a network request before generation. The 8,192-token cap is a lab choice, not the model's context limit. Roll back the gate by removing `check_prompt_budget` from the provider. JSONL is a local teaching prototype instead of the roadmap's eventual PostgreSQL event log; it has no transactional or durability guarantee. The ignored session folder grows with each request and contains synthetic evidence only; it has no retention policy. Inline synthetic results replace separate hashed files to reduce complexity; large or real results need a reviewed storage design. Tools read fixtures, no financial actions are authorized, and an unavailable beneficiary outcome remains UNKNOWN. Retry/backoff and remote-call deadlines are not implemented. Roll back session recording by omitting `session_path`.

**Budget:** INR 5,000 initial envelope, INR 10,000 ceiling. The latest 20-case Gemini run recorded 4,589 input and 1,195 output tokens, approximately $0.002940 at then-published paid rates; actual charges and earlier failed-call usage remain unverified. No paid service or live model call was added for Week 2 local session work. Earlier detailed evaluations and decisions remain in Git history; see `git log -- docs/PROGRESS.md docs/BUDGET.md docs/adr` and `evals/`.
