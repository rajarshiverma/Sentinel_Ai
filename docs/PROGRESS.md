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
- [ ] **Integration and review:** v0.2 remains on hold. Review found unsupported prior reports and stale follow-up versions; fixes and offline regressions pass, pending re-review and learning assessment. Integration test commit: `c025b0c`; provenance fix pending.

Project documentation and review workflow: `7244045`, `84aed2a`, `3b6caa3`.

**Latest verification:** 2026-12-12, `.venv312\Scripts\python -m pytest -q`: 84 passed, one OpenTelemetry deprecation warning; `git diff --check` passed. Mock evaluation: 20/20, local p50 0.030 ms and p95 0.057 ms (20 cases, no network). In 100 in-memory replays of a 10-event session, p50 was 0.295 ms and p95 0.354 ms. New regressions reject unrecorded/unsupported prior outcomes, stale or unfinished follow-ups, and a failed initial-report write. No live calls were made for these fixes. Earlier live Gemini follow-up results remain in Git history; one corrected development case passed, not a quality benchmark.

**Current decisions and limits:** Initial reports are appended to the same local session log; compaction requires a matching recorded report and checks its diagnosis against saved evidence. Follow-ups require the latest report and record its parent version; older sessions without a recorded initial report fail closed. This protects against accidental mismatch and unsupported outcomes, not tampering. JSONL assumes a single writer but does not enforce it; it is not transactional or safe for concurrent follow-ups. Durable recovery is Week 4. Follow-up defaults to mock. Explicit Gemini follow-up accepts unchanged synthetic fixtures and allowlisted tool-status history; its byte prefilter and token margins are not hard model-limit guarantees. The HTTP API remains mock/initial-only. Grok was added at user request; Claude and Grok are offline tested only. Runbook snapshots are reference guidance and cannot authorize actions. Financial actions are not authorized; missing beneficiary outcomes remain UNKNOWN. Roll back session recording by omitting `session_path`.

**Budget:** INR 5,000 initial envelope, INR 10,000 ceiling. The Week 1 20-case Gemini run recorded approximately $0.002940 at then-published paid rates. The two completed Week 2 follow-ups recorded 640 input and 137 output tokens, approximately $0.0003655 at the published paid text rates; actual charges and earlier failed-call usage are unknown. Earlier detailed evaluations and decisions remain in Git history; see `git log -- docs/PROGRESS.md docs/BUDGET.md docs/adr` and `evals/`.
