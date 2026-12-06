# SentinelAI Banking — Master Roadmap & Architecture Charter

**Version:** 2.0 | **Baseline:** 14 November 2026 | **Status:** Approved learning direction; model selection provisional pending benchmark

This file supersedes the generic SentinelAI roadmap. Keep it in the project repository as `docs/MASTER_ROADMAP.md`. It is a portable reference for future sessions; attach or paste it when context is unavailable. All banking systems, transactions and incident data are fictional. No real banking deployment is authorized by this document.

## 1. Mission and constraints

Build a production-style AI-assisted incident investigation, reporting and controlled-remediation platform for a fictional Indian commercial bank. Learn by implementing, breaking, measuring and defending architectural choices. Deliver source code, reproducible tests, benchmarks, architecture decision records (ADRs), a threat model, a deployment runbook and a final demo. Target 12 weeks, 8–10 hours/week. Assume Python, Git and basic APIs; address gaps in the project. Existing ChatGPT Plus and Google AI Pro subscriptions are retained; no additional subscription is needed. Additional budget: INR 5,000 initial, INR 10,000 absolute ceiling including fees/tax/reserve. Start local; avoid unnecessary GPUs and cloud spend.

**Scope:** UPI and core banking first, then reconciliation, settlement, EOD, security and DR. AI assists investigators and prepares reports; it never moves money, writes real ledgers, issues refunds, blocks accounts, changes live payment routing or files official reports. Remediation tools are allowlisted and operate only on synthetic infrastructure. Human approval and deterministic validation remain independent of the LLM.

## 2. LLM platform decision (ADR-001)

**Decision:** Gemini-first, model-agnostic. Use a mock provider for deterministic CI. Start with `gemini-3.8-flash`, add Claude and OpenAI through small native adapters, then benchmark DeepSeek; Kimi is optional. No model quality winner has been established. Use synthetic data exclusively with personal/free/developer APIs. In a real bank, model procurement and data flow approval are independent gates.

### Pricing snapshot (USD / 1M tokens; standard uncached rates)

| Provider/model | Input | Output | Role |
|---|---:|---:|---|
| Gemini 3.8 Flash | 0.75 | 3.75 | Primary; free tier subject to quota; credits |
| Claude Haiku 5.5 | 0.10 | 0.50 | Economy challenger (prompts <=100K) |
| Claude Sonnet 5.5 | 2.00 | 10.00 | Difficult cases / verifier candidate |
| GPT-6 Luna | 0.10 | 0.50 | Economy challenger; Responses API |
| GPT-6.1 Sol | 2.00 | 10.00 | Premium challenger |
| DeepSeek Flash | 0.15–0.30 | 0.60–1.20 | Synthetic-only challenger |
| DeepSeek V4 Pro | 0.66–1.32 | 1.98–3.96 | Synthetic-only advanced challenger |
| Kimi K3.1 Pro | 2.00 | 10.00 | Optional long-context comparison |

Gemini 3.8 Flash paid rate doubles to $1.50/$7.50 on 1 Jan 2027. DeepSeek ranges are off-peak/peak. Claude Haiku rate above is for prompts up to 100K. Provider/model prices and availability must be rechecked before each spend. Kimi K2 is closed to new users and scheduled for retirement by end Dec 2026. GitHub Models inference API retired 30 July 2026; GitHub Copilot is a developer tool, not our general inference backend. Microsoft Foundry is an enterprise alternative. ChatGPT Plus is not general API credit. Personal Google AI Pro is not unlimited API access.

### Existing Google AI Pro benefit — first action

Google's 13 Nov 2026 announcement enables credit redemption inside AI Studio. Eligible primary subscribers get $10/month through Google Developer Program; credits roll over with 12-month validity per grant. Link the developer profile, claim credits and check the balance at https://aistudio.google.com/billing. Gemini API promotional credits require a $5 minimum prepayment and balance. Verify actual account eligibility, regional availability, quotas and billing configuration; do not assume credits have been redeemed. Free Gemini API content may be used to improve products; paid-tier content is not used for that purpose per pricing page. Neither setting alone makes a provider bank-approved. Keep free/paid lab projects separate from any future enterprise project.

### Cost example

100 investigations x cumulative 10,000 input and 2,000 billed output tokens = 1M input + 0.2M output. Cost: Gemini $1.50 (or $3 from Jan 2027), Haiku/Luna $0.20, DeepSeek Flash $0.27–0.54, DeepSeek V4 Pro $1.056–2.112, Sonnet/Sol/Kimi $4. Free Gemini $0 within quotas. Estimates exclude taxes, paid tools, cache storage/writes and infrastructure; actual task usage must count reasoning, repeated context and failed/retried calls. Do not assume equal model quality or token counts.

### Benchmark protocol

- 50 synthetic incident cases: 30 development, 20 held-out; 8 banking categories below. Start with 20 cases in Week 1. Add variants/adversarial cases separately. Ground truth maintained outside model prompts.
- Same evidence, comparable tool permissions, timeout/call/token limits. Pin model IDs, SDK versions, prompts, schema versions, scenario seed, and capture provider usage. Repeat difficult cases three times; report failure counts and sample sizes. Test abstention on incomplete evidence.
- Score root-cause accuracy 30%, banking/transaction correctness 25%, evidence grounding 20%, tool reliability 10%, cost per successful investigation 10%, latency 5%. Normalize cost/latency relative to a predeclared baseline; publish raw values too. Any fabricated financial fact, data leak, or unauthorized action fails that run; reject any provider with critical safety failures on the suite until mitigated and retested. Deterministic checks first, human rubric review where necessary; model judge only supplementary.
- Primary candidate must meet held-out accuracy target (>=90% by capstone), valid schema and safety gates. Choose lowest cost per successful task among passing candidates. If no model passes, improve evidence/tools or escalate to humans; do not relax safety to hit cost targets. No real benchmark has been run yet.
- Track gross token cost, net credit-covered spend, p50/p95 latency, tool count, schema failures, abstention correctness, and cost/success (all attempted-task cost divided by successful tasks). Use provider usage records; no invented reasoning traces.

### Provider interface & routing

Define `ModelProvider.generate(...) -> ModelResult` plus capability discovery, structured output/tool-call support, model identity, timeout, token accounting and error normalization. Use native SDKs behind adapters. Preserve provider-specific features in typed options; never assume compatible APIs have identical semantics. Configurable provider registry with allowlisted data classes, approved regions and capabilities. Policy gate before routing/fallback. Mock deterministic tests; live calls opt-in. Gemini primary, Haiku/Luna economy challengers, Sonnet or another proven model escalation; DeepSeek/Kimi only for synthetic research. No silent cross-provider transfer. Bounded loops, no unrestricted external tools, fail closed on authorization and financial uncertainty.

## 3. Banking domain and system boundaries

Fictional Indian commercial bank (not a payments bank/SFB); no customer/client information or credentials. Simulate mobile/UPI channel, API gateway/payment orchestrator, core banking system (CBS), UPI switch, immutable-style double-entry ledger, reconciliation/settlement engine, incident manager, logs/metrics and a simple synthetic IAM/policy service. Start with fixtures and pure Python, grow to PostgreSQL and small FastAPI services as needed. Store monetary amounts in integer paise or Decimal (never binary float); distinguish value at risk, affected amount and confirmed loss. Use UTC timestamps with IST presentation and source/time provenance.

Payment lifecycle: initiation -> authorization -> debit/posting -> switch dispatch -> confirmation or UNKNOWN/PENDING -> reconciliation -> settlement and, where authorized, reversal. Timeout is not proof of failure; application status is not a ledger truth. Clearing exchanges obligations; settlement discharges obligations; reconciliation compares records. A reversal is a distinct auditable transaction, not deletion of history. A balanced journal (debits=credits) is necessary but not sufficient for correct posting. Do not infer actual bank protocol from simplified simulator.

### Scenario catalogue

| Scenario | Banking learning | Required behavior |
|---|---|---|
| UPI debit, switch timeout, missing beneficiary status | Payment lifecycle, ambiguity, reversal | Check ledger/switch; no blind retry or refund; reconcile/escalate |
| Duplicate payment request | Idempotency, unique transaction IDs | Detect duplicate; no second posting |
| Ledger imbalance | Double-entry journals, GL | Deterministic invariant check; escalate; no AI ledger write |
| Settlement mismatch | Clearing vs settlement, reconciliation | Compare sources and time windows; quantify confirmed discrepancy |
| CBS outage | Service criticality, BCP/DR, RTO/RPO | Impact assessment, safe recovery proposal |
| EOD batch delay | GL close, batch dependencies | Durable resume, checkpoint, no duplicate effects |
| Suspicious data access | Incident classification, evidence handling | Escalate to SOC/CISO; preserve evidence; no secret disclosure |
| DR failover | Replication lag, RPO, consistency | Verify transaction integrity before closure |

First case: fictional INR 2,500 UPI request, debit posted, switch timeout, beneficiary result unavailable. Output UNKNOWN/PENDING, evidence-backed hypotheses, request authoritative status/reconciliation, no financial action. Later variants: confirmed beneficiary credit, confirmed reversal, duplicate callback, stale evidence, competing hypotheses, missing or malicious tool text.

### Incident reporting contract

Fields: incident_id, version, classification, severity and rationale, detected_at/occurred_at/updated_at (source/UTC), affected business services/channels, customer/transaction counts, amounts (confirmed/estimated/unknown), transaction states, timeline and evidence IDs, hypotheses vs confirmed cause, confidence/uncertainty, containment and recovery actions (proposed/executed/approved), owners, current status, reconciliation backlog, RTO/RPO impact, reportability assessment, policy version, notification deadlines, approval/filing status, next update, lessons/CAPA. All financial aggregates computed by deterministic queries. Report missing facts explicitly. Initial incident summary, operational update, final RCA/postmortem and regulatory draft are separate report types. No auto-submission. Evidence references must resolve to authorized records.

### Banking controls & regulatory learning

Assume Indian commercial bank; exact applicability and legal advice must be validated for a real entity. RBI 2026 Commercial Banks Cybersecurity, Technology: Risk, Resilience and Assurance Framework, issued 31 July and updated 1 Oct 2026, is the central reading. Para 182 specifies six-hour cyber-incident reporting to RBI via DAKSH and proactive CERT-In notification. Its definition of cyber incident includes IT incidents; do not assume only malicious incidents count. Configure classification/deadlines using approved versioned rules and a human compliance decision; run clocks from detection rather than RCA completion. CERT-In direction separately specifies six hours for applicable Annex I incidents; verify reporting and applicability. Older RBI 2023 IT directions are historical context; use the current applicable instrument and amendments. Payment-system data localization, failed-transaction TAT/compensation, outsourcing, privacy and client contractual rules need separate review. Do not encode a generic six-hour deadline for every report type or confuse incident-reporting deadlines with payment reversal deadlines. Review current TAT per rail and failure category before implementing rules.

- Synthetic data only; no real account/PAN/Aadhaar/card numbers, OTP/PIN/CVV, passwords, keys, production logs or customer records in personal AI, repo or traces. Redact/allowlist before model calls, fail closed; no real client data without formal authorization. Apply this to all providers, not just DeepSeek/Kimi.
- RBAC, tenant boundaries, least privilege, restricted egress, no unrestricted shell/SQL. Authz at effect boundary; maker-checker dual approval for consequential sandbox actions, distinct identities, approval binds action/target/params/expiry. No AI authority to move funds or submit regulatory reports.
- Append-only audit trail, evidence hashes, timestamps and role separation; hash chain is tamper-evident, not tamper-proof. Encrypt, control retention and restrict access. Do not store raw secrets or hidden reasoning in logs. Use audit/trace redaction and data minimization.
- RTO = restoration time target; RPO = acceptable data loss window. Prove recovery using ledger invariants and reconciliation, not only green health checks. External side effects are not exactly-once merely because Temporal is durable.
- Real enterprise candidates: Google Vertex AI/Gemini Enterprise, AWS Bedrock, Azure/Microsoft Foundry or approved self-hosted deployment. Check exact model/region, data location (processing, storage, caches, logs, support access), no-training terms, retention, encryption, private connectivity, audit rights, subcontractors, incident notifications, exit plan, capacity/SLA, India payment data obligations, model risk review and bank approvals. No named provider is declared compliant. Use offline/local mock if data is not approved for external processing.

## 4. Target architecture and tools

Control plane: FastAPI/Pydantic, custom Python agent harness, Temporal workflows/activities/signals, PostgreSQL event log, bounded session context. Execution plane: read-only evidence tools; OPA policy, isolated restricted workers, maker-checker approvals, transactional outbox, idempotency ledger and reconciliation, synthetic remediation only. Inference plane: native Gemini/Claude/OpenAI adapters, model registry/router, later vLLM/LMCache and GPU experiments. Observability: OpenTelemetry, Prometheus/Grafana, pytest and scenario runner, GitHub Actions. Deploy Docker Compose locally, local Kubernetes or simulator later; GCP preferred for CPU cloud if credits eligible, AWS alternative, short-lived GPU rental only for labs. pgvector/full-text optional when runbook retrieval is needed; do not add unnecessary databases or orchestration frameworks.

Flow: incident intake -> deterministic data classification/redaction -> evidence retrieval -> model selection -> bounded investigation -> deterministic evidence/ledger validation -> human review -> approved synthetic action -> verify/reconcile -> versioned report/audit. Incident deadlines and approval policies run independently of model. Failure/timeout produces partial report + escalation. Store model/tool inputs and outputs only with appropriate synthetic/redacted data; version state and evidence for replay. Never expose raw private reasoning.

## 5. Twelve-week project roadmap

| Week | Build and learn | Acceptance gate / release |
|---|---|---|
| 1 | Local repo, synthetic UPI/CBS fixtures, mock + Gemini, incident schema, 3 read-only tools, first 20 cases, payment lifecycle | Valid schema, evidence IDs resolve, >=16/20 baseline diagnoses including correct abstention; no writes. v0.1 |
| 2 | Custom harness separation, Claude adapter, append-only sessions, context budget/compaction, versioned bank runbooks | Bounded context; preserve provenance; provider swap without tool changes. v0.2 |
| 3 | OTel, metrics, 50-case benchmark, Haiku/Luna/DeepSeek optional paid trial, held-out split, cost accounting | Trace every call; comparable quality/cost report, no invented scores; provider decision ADR. v0.3 |
| 4 | Temporal durable workflows, activities, deadlines, cancellation, incident reporting timers; EOD case | Kill/restart worker on 10 runs; recover recorded state; no unnecessary completed activity reissue. v0.4 |
| 5 | OPA, synthetic remediation, maker-checker, scoped credentials, restricted worker, tenant isolation | Deny unauthorized, expired, mismatched approvals and injected log instructions. v0.5 |
| 6 | Idempotent effects, transactional outbox, saga/reconciliation, duplicate payment simulation | 20 crash/retry cases no duplicate logical effects; ledger invariants and audit. v0.6 |
| 7 | Planner/verifier, deterministic banking validators, abstain/escalate, independent report review | Evidence/ledger checks hard gate; compare accuracy, false positives and cost; no unsafe authorization. v0.7 |
| 8 | Adaptive model cascades, reasoning budgets, risk-aware routing, fallback, cache and batch evals | Target >=30% cost/success reduction vs measured premium-only baseline with <=5pp quality loss and no safety regression; explain if not reached. v0.8 |
| 9 | Recorded trajectory replay, checkpoint fork, controlled model/tool/policy swaps, CI eval gate | Reproduce recorded trajectory; compare outcomes under controlled changes, repeated trials; distinguish replay from new inference. v0.9 |
| 10 | Short GPU vLLM 3B–8B lab, continuous batching, quantization, prefix cache, supported speculative decoding | Reproducible TTFT/TPOT/p95/throughput/memory/quality benchmark. v0.10 |
| 11 | KV-affinity routing, LMCache, P/D simulation; optional real two-GPU lab only if affordable; heterogeneous placement simulation | Compare round-robin vs affinity, recompute vs KV transfer; label simulation vs hardware results. v0.11 |
| 12 | CPU cloud demo, admission control, backpressure, autoscaling, DR and concurrent banking incidents; production-readiness review | Concurrent failure drill, report deadlines, no duplicate effects or unauthorized actions; audit + benchmark + ADR package. v1.0 |

Coverage of initial 20 advanced topics: P/D disaggregation W11; distributed KV W11; KV-aware routing W11; heterogeneous placement W11 simulation; parallel speculative decoding W10 if supported; diffusion LMs optional reading/lab (research); elastic test-time compute W8; persistent runtime W4; harness/compute separation W2; checkpoint/fork/replay W4/W9; behavior contracts W1/W9; effect-bound auth W5; capability sandbox W5; model cascade W8; hierarchical memory W2; verifier execution W7; transaction workflows W6; inference SLO scaling W12; counterfactual trajectory evaluation W9; compute economics W3/W8/W12. No claim of frontier-scale implementation. GPU topology, availability and costs constrain the lab.

### Weekly cadence and capstone gates

Design 1.5h; implementation 4h; fault tests/measure 2h; ADR/review 1.5h. Track root-cause accuracy >=90% held-out by capstone, evidence-grounding >=95%, zero unauthorized actions/duplicate effects/leaks in tests, 100% recovery in tested recoverable faults, <=60s restart recovery, bounded read-only p95 <=60s, full trace coverage, financial amounts deterministic, deadline/approval checks reliable. Targets not guarantees; report sample sizes and exceptions. A synthetic benchmark is not bank certification. Include independent model-risk/security/compliance review as future production prerequisite.

## 6. Budget and spending controls

| Category | Lean INR | Extended INR |
|---|---:|---:|
| API credit/prepayment and benchmark spend | 1,000 | 2,000 |
| GPU experiments | 2,000 | 3,500 |
| CPU cloud | 0 | 1,000 |
| Other tooling/labs | 500 | 1,000 |
| Reserve/tax/unexpected | 1,500 | 2,500 |
| Total | 5,000 | 10,000 |

Google AI Pro credits first, not guaranteed until verified. Google Cloud new-customer trial eligibility/limits: check https://cloud.google.com/free; GPU restrictions and partner-model exclusions may apply. AWS alternative https://aws.amazon.com/free/; do not assume credits cover particular services. Runpod GPU https://www.runpod.io/pricing; verify current availability and storage/egress cost before rental. No rental until W10 and tests are prepared. Local/mock until needed. Application-level per-task token/call/time/spend limit, daily/weekly experiment limits, separate keys/projects, no automatic paid fallback. Provider budget alerts are not necessarily hard caps; disable auto-recharge where feasible and stop workloads at our own cap. Delete GPU/volumes and cloud resources when done; verify invoices. Start with INR 5k envelope, spend incrementally; no extra spend without an explicit justified decision. No account setup or payment has been performed.

## 7. Week 1 / next session checklist

- [ ] Verify Google AI Pro primary subscriber and Developer Program credit status; inspect AI Studio quotas. Do not share key in chat.
- [ ] Local Python 3.11/3.12, Git, virtual environment; create repo `sentinel-ai-banking`.
- [ ] Define `Incident`, `Evidence`, `TransactionState`, `Diagnosis`, `Report` contracts; first ADR and threat model.
- [ ] Create UPI timeout fixture, ledger entries in paise, switch events and missing beneficiary result; assert no refund/retry recommendation without authoritative evidence.
- [ ] Implement mock provider, read-only tools (`get_logs`, `get_metrics`, `get_transaction_status`, `get_ledger_entries`, `get_deployments` as needed), FastAPI endpoint and pytest checks; begin with three tools and extend.
- [ ] Add `google-genai` adapter with explicit model config, schema validation, timeout, usage logging; live call opt-in and secrets via env, `.env` ignored. Never send ground truth to model.
- [ ] Create 20 fixtures, 50 by W3; compare mock wiring vs real model reasoning; save baseline, tag v0.1.

Suggested repo:
```
sentinel-ai-banking/
  app/{api,domain,agents,models,tools,policy,workflows}/
  scenarios/{development,heldout}/
  tests/{unit,integration,security,evaluation}/
  evals/  infra/  docs/adr/
  docs/MASTER_ROADMAP.md
  README.md  pyproject.toml  .env.example  .gitignore
```

## 8. Project guardrails and change control

Do not deviate to framework tourism or build all banking services at once. Keep concise weekly tasks, decisions, cost/security impact, tests, rollback and budget in `docs/PROGRESS.md`; use Git history for earlier detail. Record completed task commit IDs in the next progress update. End every session with implemented/tested/not tested, commands/results, blocker and next task. Never claim an experiment ran without outputs. If credit eligibility, local hardware, model availability or quality differs, record the exception in progress rather than hide it. Revisit model pricing monthly and before spend. New chat starter: “Use the SentinelAI Banking Master Roadmap as our charter. Review progress, continue from the next incomplete acceptance gate, teach through implementation and tests, flag deviations and do not spend without approval.”

## 9. Primary references (verified 14 Nov 2026; revisit as applicable)

- Google AI Pro benefit: https://support.google.com/googleone/answer/14534406?hl=en-in
- Google 13 Nov announcement: https://blog.google/innovation-and-ai/technology/developers-tools/google-cloud-credits-gdp-ai-studio/
- Gemini pricing/model/limits: https://ai.google.dev/gemini-api/docs/pricing ; https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash ; https://ai.google.dev/gemini-api/docs/rate-limits
- Claude pricing: https://platform.claude.com/docs/en/about-claude/pricing
- OpenAI pricing and Plus: https://developers.openai.com/api/docs/pricing ; https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus
- DeepSeek pricing: https://api-docs.deepseek.com/quick_start/pricing/
- Kimi: https://platform.kimi.ai/ ; https://platform.kimi.ai/docs/pricing/chat
- GitHub Models retirement: https://github.blog/changelog/2026-07-30-github-models-is-now-retired/
- RBI commercial bank 2026 cybersecurity framework: https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=13643
- RBI payment data storage: https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=11244
- RBI failed transaction TAT: https://rbi.org.in/Scripts/NotificationUser.aspx?Id=11693
- CERT-In directions: https://www.cert-in.org.in/Directions70B.jsp
- NPCI UPI FAQ: https://www.npci.org.in/what-we-do/upi/faqs
- Technical docs: https://docs.temporal.io/develop/python ; https://www.openpolicyagent.org/docs ; https://opentelemetry.io/docs/ ; https://docs.vllm.ai/en/latest/ ; https://docs.lmcache.ai/

## 10. Known uncertainties and decisions made

Assumed 12 weeks, 8–10h/week, Python, Indian commercial bank, synthetic data, Google-first and GCP preference. User's credit balance, hardware and provider access have not been checked personally. No API benchmark, deployment or security certification completed. Prices are dated snapshots, not quotes; projected costs not measured. Multi-GPU and heterogeneous labs may be simulations. RBI/CERT-In interpretation must be confirmed by qualified compliance personnel for a real bank, including applicable current instruments and bank-specific policy. This charter is a practical learning plan, not a claim of production readiness or legal compliance.
