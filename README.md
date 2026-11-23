# SentinelAI Banking lab

Synthetic incident investigation exercises for a fictional Indian commercial bank. The [master roadmap](docs/MASTER_ROADMAP.md) is the project charter. No real customer data, money movement, or official reports.

## Run Week 1 locally

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m app.evaluate
.venv\Scripts\python -m uvicorn app.api:app --reload
```

Open `http://127.0.0.1:8000/incidents/UPI-001/report`. The default provider is deterministic and offline. Ground truth remains in scenario files and is never sent to a model. The 20-case score checks wiring only; it does not establish model quality.

For a deliberate Gemini experiment, install `.[gemini]`. The adapter reads `GEMINI_API_KEY` and `GEMINI_MODEL` from `.env` or your shell. It reads `SENTINEL_ALLOW_LIVE=1` only from the shell, so a key file alone cannot start a live call. The evaluation runner limits calls, wall time, and estimated paid usage; the provider itself does not know the account tier or enforce account spending. Check billing and quota in AI Studio. Never commit keys or real data.

For a bounded single-case model check after approval, run `.venv\Scripts\python -m app.probe_models gemini-3.1-flash-lite --live`. It makes one synthetic request, validates the result, and prints a short summary without the key.

The provisional default is `gemini-3.1-flash-lite`. The latest completed 20-case development run scored 17/20, but an unsupported reversal claim was blocked by validation. Model approval and v0.1 remain on hold pending mitigation and a clean retest. A failed investigation returns a `partial_summary` with no diagnosis and manual escalation.

A later targeted duplicate-request probe passed, but the following 20-case retest stopped after three provider errors in six attempts. Check `docs/PROGRESS.md` for the current gate status before running more live calls.

## First learning exercise

Read `UPI-001`: a debit is posted, but the switch timed out and the beneficiary result is absent. Run `test_first_case_preserves_ambiguity_and_money`; then change the switch evidence to an authoritative beneficiary credit and compare the diagnosis. A timeout says only that the response was not received. It does not prove failure or authorize a retry or refund.
