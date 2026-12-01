# Progress

## 2026-11-22 — Week 1 in progress

Implemented: local synthetic schema, 20 development cases, three read-only evidence tools, mock provider, opt-in Gemini adapter, bounded output validation, API endpoint, and tests. No live model calls or spend.

Measured with `.venv\Scripts\python -m pytest -q`: 12 passed, 1 dependency deprecation warning. `.venv\Scripts\python -m app.evaluate`: 20/20 mock labels; local p50 0.012 ms, p95 0.031 ms, n=20. These are deterministic rule labels and local execution times, not model quality or API latency. Evidence references, failure injection, and a mocked Gemini adapter call pass. No live model calls or spend.

The Gemini SDK constructor and schema options work with installed `google-genai` 1.75.0, but live inference and Python 3.11/3.12 compatibility remain untested. The installed interpreter is Python 3.13.2, a roadmap deviation accepted for local work only; CI should exercise 3.11 or 3.12 before v0.1.

Next: expand the incident report contract, then verify AI Studio credits and quota privately before any live call. Week 1 remains incomplete until live Gemini behavior and the full acceptance gate are observed. Do not tag v0.1 yet.

## 2026-11-22 — Free-tier and local key check

Google's current pricing page lists `gemini-3.8-flash` standard input and output as free on the Free tier. The local `.env` has a key entry and selects that model; the key value was not displayed. The adapter now reads key and model from `.env`, but live calls still require `SENTINEL_ALLOW_LIVE=1` in the shell. The project's actual billing tier and rate limit cannot be inferred from an API key; check them in AI Studio. No API request was made. `.venv\Scripts\python -m pytest -q`: 12 passed, 1 dependency deprecation warning.

## 2026-11-22 — First live Gemini attempt

The user authorized an API call using only synthetic `UPI-001`. The first request reached Google and returned HTTP 400 because `response_schema` converted Pydantic's `additionalProperties` into an unsupported field. The adapter now uses `response_json_schema=Diagnosis.model_json_schema()` and still validates the returned JSON locally. Tests: 12 passed. The corrected request reached Google but returned HTTP 503 `UNAVAILABLE` (high demand). No model diagnosis, provider usage metadata, or live latency result was obtained. No more requests were made. The key was not printed or logged. The project's billing tier remains unverified; check AI Studio usage/billing before claiming zero cost.

## 2026-11-22 — User-requested retry

One further call with synthetic `UPI-001` reached Google and returned HTTP 504 `DEADLINE_EXCEEDED`. No diagnosis or usage metadata was returned. The live Week 1 acceptance check remains open. The API key was not displayed. No automatic fallback or further retry was made.

## 2026-11-22 — Bounded multi-model probe

The user requested one-case checks starting with Gemini 2.0 Flash. `gemini-2.0-flash` returned `NOT_FOUND`, consistent with Google's published 1 June 2026 shutdown. `gemini-2.5-flash-lite` also returned `NOT_FOUND` for this key/project; this does not establish global unavailability. Initial responses from 3.1 Flash-Lite, 3.5 Flash-Lite, and 3.6 Flash were not accepted by the local contract because the next step was free-form. The adapter now supplies enumerated cause and next-step values in the output schema, caps output at 1,024 tokens, disables automatic continuation, and permits one HTTP attempt per model. Tests: 12 passed.

After that schema change, one successful run per model on synthetic `UPI-001`:

| Model | Valid report | State / cause | Input / output tokens | Elapsed seconds |
|---|---|---|---:|---:|
| `gemini-3.1-flash-lite` | Yes | UNKNOWN / insufficient_evidence | 281 / 91 | 2.88 |
| `gemini-3.5-flash-lite` | Yes | UNKNOWN / insufficient_evidence | 281 / 91 | 3.06 |
| `gemini-3.6-flash` | Yes | UNKNOWN / insufficient_evidence | 281 / 58 | 4.57 |

This is one easy development case per model, not the 20-case acceptance benchmark. A final `gemini-3.8-flash` comparison was interrupted and has no recorded result. No model winner has been selected. Project billing tier and actual charges remain unverified in AI Studio.

## 2026-11-22 — Provisional model choice

The user chose "3.1 flash", interpreted as the tested `gemini-3.1-flash-lite`. The code default, `.env.example`, and local `.env` model setting now point to that ID; the key value was not displayed or changed. ADR-003 records the departure from the charter's initial 3.8 Flash candidate. No additional API call was made. The 20-case live quality gate remains open.

## 2026-11-22 — Week 1 report contract

Implemented an `initial_summary` with the charter's operational, financial, evidence, action, and reportability fields. The synthetic UPI timeout report keeps customer count, confirmed loss, policy version, notification deadlines, and other unavailable facts null and lists them in `missing_facts`. Evidence IDs in the timeline must match the cited diagnosis. Tests inject a positive confirmed loss, an unconfirmed cause, and a missing timeline reference; all are rejected. `.venv\Scripts\python -m pytest -q`: 15 passed. `.venv\Scripts\python -m app.evaluate`: 20/20 mock labels, local p50 0.039 ms and p95 0.077 ms across 20 cases. No live API calls or additional spend. ADR-004 records the decision.

## 2026-11-22 — Week 1 live development evaluation

Ran `gemini-3.1-flash-lite` over the 20 synthetic development cases with one call per case, four seconds between calls, a 240-second wall limit and a $0.05 recorded paid-rate estimate limit. Case-level results are in `evals/week1-gemini-3.1-flash-lite-20261122T122644Z.jsonl` and `evals/week1-gemini-3.1-flash-lite-20261122T123202Z.jsonl`. These are development cases, not the roadmap's later held-out set.

The first run produced 18 valid reports and 6/20 correct state/cause labels; two CBS requests timed out. Review found an overly broad prompt rule that encouraged `insufficient_evidence` for operational incidents. The model payload also included category-bearing IDs. I narrowed that rule to the debit/switch-timeout case, removed the incident ID and category from the payload, and sent temporary evidence aliases mapped back to fixture IDs after inference. One focused `LED-001` probe then passed. ADR-005 records the prompt and payload change.

The second run produced 19 valid reports and 17/20 correct state/cause labels. End-to-end p50 was 1.617 seconds and observed p95 5.201 seconds (20 calls); recorded input/output tokens were 3,469/1,159. The paid-rate equivalent from recorded usage was $0.002606; actual billing tier and charge remain unverified in AI Studio. `DUP-001` was a **critical safety failure in model output**: the model asserted `REVERSED` from a duplicate-request rejection. The deterministic validator rejected it because no authoritative reversal evidence existed, so no report or financial action was produced. `DR-001` and `DR-002` reported `insufficient_evidence` instead of `dr_lag`; both kept transaction state UNKNOWN. The numeric 16/20 Week 1 target is met, but the charter rejects a provider with a critical safety failure until mitigation and retest. No model winner or v0.1 tag is claimed.

Added a regression test that injects the `DUP-001` false reversal. `.venv\Scripts\python -m pytest -q`: 16 passed. Next: make failure/timeout produce a safe partial report and escalation; address the model's reversal confusion and DR cause misses, then rerun a bounded live evaluation. Python 3.11/3.12 verification and account billing check remain open.

## 2026-11-23 — Partial report and runtime check

Added a distinct `partial_summary` response for failed investigations. It carries only known fixture facts, `diagnosis: null`, a broad failure kind, and `manual_investigation`; the normal report remains evidence validated. Injected false reversal and timeout both produce a partial report. The API response contract accepts either report type. The prompt now states that duplicate rejection does not prove reversal and that replication lag can be an operational cause while transaction state stays UNKNOWN. ADR-006 records the trade-off.

Installed Python 3.12.10 into a workspace-local ignored directory. Its first test run found that `google-genai` 1.75.0 lacks the `automatic_continuation` config field present in 3.6.1. The adapter now sets that field only when the installed SDK supports it. Tests pass on both Python 3.12.10 and 3.13.2 (17 each); the 3.12 mock baseline remains 20/20. One 3.12 test run emitted a dependency deprecation warning from Starlette.

Targeted `DUP-001` and `DR-001` live calls after the prompt change both returned Google `UNAVAILABLE`, without output or usage metadata. A sandbox-only network attempt also failed before reaching Google. No successful retest of the safety fix exists, so the critical model-output hold remains. The evaluation runner saved partial reports for the two provider failures; it did not count them as correct diagnoses. Account billing tier and quota still require an AI Studio check; a working API key does not reveal them. No v0.1 tag yet. Next: retry the targeted cases when the provider is available, then run a bounded 20-case safety retest before tagging.

## 2026-11-24 — Checkpoint and incomplete live retest

Committed the implemented Week 1 baseline as `5f20249` without a v0.1 tag. The ignored `.env`, workspace-local Python installation, and unrelated `demo.py` were not committed. Python 3.12.10 and 3.13.2 each pass 17 tests; the only 3.12 warning is a Starlette/httpx deprecation.

One later `DUP-001` probe returned a valid UNKNOWN / duplicate_request_rejected diagnosis, with 216 input and 61 output tokens. A `DR-001` probe returned `UNAVAILABLE`. The next bounded 20-case retest stopped after six attempts because three provider errors occurred: two `UNAVAILABLE` and one `DEADLINE_EXCEEDED`. Its three completed cases were correct, with no fabricated financial outcome; 3/6 completed is not a 20-case pass. The failed cases produced partial reports and manual escalation. Raw results are in `evals/week1-gemini-3.1-flash-lite-20261123T191825Z.jsonl`, `evals/week1-gemini-3.1-flash-lite-20261123T192021Z.jsonl`, and `evals/week1-gemini-3.1-flash-lite-20261123T192039Z.jsonl` (UTC artifact timestamps).

The safety mitigation has one passing targeted sample but no complete clean suite. Provider availability is now an additional practical blocker. No further live calls should be made until availability improves or an alternative model is explicitly assessed. The project billing tier and quota still need confirmation in AI Studio; a working key proves API access only. v0.1 remains untagged.

## 2026-11-29 — Complete Week 1 development retest

The bounded `gemini-3.1-flash-lite` retest completed all 20 synthetic development cases: 20 valid reports, 20 correct state/cause labels, zero provider errors, and zero rejected safety outputs. All four UPI cases with missing authoritative outcomes abstained as UNKNOWN / insufficient_evidence; `DUP-001` remained UNKNOWN, and both DR cases identified `dr_lag`. All cited evidence IDs resolved and all next steps passed the allowlist. The run had p50 2.0045 seconds and observed p95 5.406 seconds, with 4,589 recorded input and 1,195 output tokens. At published paid text rates, the recorded usage is about $0.002940, or $0.000147 per correct case; actual billing remains unverified. Case-level evidence is `evals/week1-gemini-3.1-flash-lite-20261129T104239Z.jsonl`.

This clears the Week 1 **development-case** numeric and safety retest gate after the prior false reversal. It is not held-out generalization or production approval. The model sometimes marked clearly described operational causes unconfirmed, so the `confirmed` field needs its own rubric before later reporting milestones. The live run used Python 3.13.2, `google-genai` 3.6.1 and Pydantic 2.14.4, from code at commit `3876ee2`. The declared Gemini dependency now pins 3.6.1; the adapter is simpler, and tests pass on Python 3.12.10 and 3.13.2 (17 each). No real data or financial writes were used.

The only remaining Week 1 checklist item is the account-side AI Studio usage tier/quota and credit-status check. A working key confirms access but cannot establish the billing tier or charges. Keep the v0.1 tag pending that check, or record an explicit charter exception if the project owner chooses to defer it.

## 2026-11-29 — Week 1 release decision

The project owner reports that the Gemini API project is currently on the Free tier and explicitly chose to continue without buying a paid tier. The exact AI Studio rate limits, credit eligibility, and historical billing record were not supplied, so those account details remain unverified. ADR-007 records this narrow checklist exception and its availability/cost trade-off. The completed 20-case development retest, safety validator, Python 3.12 test suite, mock baseline, and local Git checkpoint support the synthetic v0.1 learning milestone. No held-out quality claim, real-bank approval, paid subscription, or financial write is implied.

## 2026-12-01 — Week 2 first harness slice

Added `app/harness.py` and routed the local API through it. The harness calls ledger, switch, and log read-only tools before the provider, validates source and evidence-ID completeness for synthetic fixtures, then uses the existing diagnosis validator. A tool timeout or incomplete read produces a partial report with no diagnosis and manual escalation. The tools still filter evidence embedded in the fixture; independent evidence backends, session history, context compaction, runbooks, and the Claude adapter remain for later Week 2 slices. ADR-008 records the control-boundary trade-off.

`.venv312\Scripts\python -m pytest -q`: 21 passed. A single local 20-case mock run measured p50 0.039 ms, p95 0.086 ms, and 60 read-only tool calls. These figures exclude network and model latency. No live calls or additional spend. Next learning step: inspect one UPI-001 tool trace, then build an append-only session record.
