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
- [ ] **Context budget and compaction:** recorded follow-up defaults to mock; Gemini path passed fake-client tests but one live attempt returned a partial report. HTTP follow-up access remains unimplemented. Commits: `cecb78f`, `1da7182`, `6b87beb`, `1c9cc4d`, `9b33b3c`, `539ad43`, `f968f65`, `9c20bdb`; integration pending review.
- [x] **Runbooks and provider swap (offline):** UPI investigations record a selected runbook snapshot; fake Claude and Grok clients use the same tools, and unsupported SUCCESS is rejected. Live behavior remains unverified. Commits: `938e754`, `4f242a4`, `aa9e190`, `ab791da`, `1806915`.
- [ ] **Integration and review:** verify Week 2 acceptance tests, conduct a fresh-session review, then release v0.2.

Project documentation and review workflow: `7244045`, `84aed2a`, `3b6caa3`.

**Latest verification:** 2026-12-08, `.venv312\Scripts\python -m pytest -q`: 78 passed, one OpenTelemetry deprecation warning. One user-requested synthetic Gemini follow-up returned `investigation_failed` after 6.36 s; no diagnosis or token usage was recorded. The saved event has insufficient detail to determine the cause. Follow-up now defaults to mock and records a safe failure stage for future attempts. Fake Gemini tests cover counted prompt, replay, count/write failure, unsafe SUCCESS and untrusted history. Replay does not resume an investigation.

**Current decisions and limits:** Follow-up defaults to mock. Explicit Gemini follow-up accepts unchanged synthetic fixtures and allowlisted tool-status history; local byte sizing is a prefilter, followed by Gemini counting the exact final prompt. The HTTP API remains mock/initial-only. The unsuccessful live attempt lacks enough diagnostics to determine its cause; its session is `.sentinel_sessions/16eb12ffa3a84fe093ff8db5df391d3e.jsonl`. The lab's 8,192-token cap and margins are not guaranteed model limits. JSONL is local, not tamper-proof or transactional, and has no retention policy; durable recovery is Week 4. Grok was added at user request; Claude and Grok are offline tested only. Runbook snapshots are reference guidance and cannot authorize actions. Tools read fixtures, financial actions are not authorized, and an unavailable beneficiary outcome remains UNKNOWN. Roll back session recording by omitting `session_path`.

**Budget:** INR 5,000 initial envelope, INR 10,000 ceiling. The latest 20-case Gemini run recorded 4,589 input and 1,195 output tokens, approximately $0.002940 at then-published paid rates; actual charges remain unverified. One Week 2 live follow-up was requested; its failed run returned no usage metadata, so its actual usage/cost is unknown. Earlier detailed evaluations and decisions remain in Git history; see `git log -- docs/PROGRESS.md docs/BUDGET.md docs/adr` and `evals/`.
