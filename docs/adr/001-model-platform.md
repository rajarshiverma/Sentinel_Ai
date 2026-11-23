# ADR-001: Gemini-first, model-agnostic lab

Date: 2026-11-22. Status: charter decision, pending benchmark.

Objective: compare providers on synthetic banking investigations without binding evidence tools to one model.

Decision: keep a small provider interface and deterministic mock for CI. Gemini 3.8 Flash is the first live candidate, subject to account eligibility, current quota and pricing, and an explicit spend decision. Add native Claude and OpenAI adapters in later milestones. No model quality winner has been established.

Alternatives: one provider only is simpler initially but weakens the planned comparison; a generic multi-provider gateway can hide differences in schema, tools, usage and data policy. Native adapters keep these differences visible.

Cost and security: local mock costs INR 0. Live calls remain opt-in, synthetic-only, and unapproved until budget and account checks. No automatic paid fallback or real banking data.

Acceptance: provider swap does not change evidence tools; record model identity, usage, failures and latency; compare held-out quality and cost before selecting a winner. Rollback to the offline mock if a provider fails the safety or budget gate.
