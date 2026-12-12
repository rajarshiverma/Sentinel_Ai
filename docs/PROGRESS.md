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
- [x] **Context budget and compaction (synthetic):** recorded follow-up defaults to mock; one corrected live Gemini UPI case passed. HTTP follow-up access remains unimplemented. Commits: `cecb78f`, `1da7182`, `6b87beb`, `1c9cc4d`, `9b33b3c`, `539ad43`, `f968f65`, `9c20bdb`, `a8b9d77`, `55783dd`.
- [x] **Runbooks and provider swap (offline):** UPI investigations record a selected runbook snapshot; fake Claude and Grok clients use the same tools, and unsupported SUCCESS is rejected. Live behavior remains unverified. Commits: `938e754`, `4f242a4`, `aa9e190`, `ab791da`, `1806915`.
- [ ] **Integration and review:** offline integration checks passed; conduct the agreed fresh-session review, then decide whether v0.2 is ready. Integration test commit: pending.

Project documentation and review workflow: `7244045`, `84aed2a`, `3b6caa3`.

**Latest verification:** 2026-12-12, `.venv312\Scripts\python -m pytest -q`: 80 passed, one OpenTelemetry deprecation warning; mock evaluation 20/20, local p50 0.029 ms and p95 0.057 ms (20 cases, no network). The integration test combines an offline provider swap, session replay, preserved UNKNOWN and oversized-context rejection. Live synthetic UPI-001 follow-up initially returned a partial report without enough detail to diagnose. A later completed response produced UNKNOWN but incorrectly hypothesized CBS outage (306 input/64 output tokens, 3.219 s). The follow-up prompt was corrected and a fixture-specific CBS evidence check added; one retest produced expected UNKNOWN/insufficient_evidence with all evidence IDs (334 input/73 output tokens, 4.703 s). This is one corrected development case, not a quality benchmark. A diagnostic wrapper also caused closed-client count failures and was corrected. Replay does not resume an investigation.

**Current decisions and limits:** Follow-up defaults to mock. Explicit Gemini follow-up accepts unchanged synthetic fixtures and allowlisted tool-status history; local byte sizing is a prefilter, followed by Gemini counting the exact final prompt. The HTTP API remains mock/initial-only. The first live failure's cause remains unknown. The synthetic CBS validator requires the cited phrase `CBS unavailable`, so real-world wording would require a richer evidence contract. The lab's 8,192-token cap and margins are not guaranteed model limits. JSONL is local, not tamper-proof or transactional, and has no retention policy; durable recovery is Week 4. Grok was added at user request; Claude and Grok are offline tested only. Runbook snapshots are reference guidance and cannot authorize actions. Tools read fixtures, financial actions are not authorized, and an unavailable beneficiary outcome remains UNKNOWN. Roll back session recording by omitting `session_path`.

**Budget:** INR 5,000 initial envelope, INR 10,000 ceiling. The Week 1 20-case Gemini run recorded approximately $0.002940 at then-published paid rates. The two completed Week 2 follow-ups recorded 640 input and 137 output tokens, approximately $0.0003655 at the published paid text rates; actual charges and earlier failed-call usage are unknown. Earlier detailed evaluations and decisions remain in Git history; see `git log -- docs/PROGRESS.md docs/BUDGET.md docs/adr` and `evals/`.
