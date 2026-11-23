# Week 1 threat model

Assets: synthetic transaction evidence, diagnosis integrity, provider credentials, and report provenance.

Trust boundaries: fixture-to-tool, tool-to-provider, provider-to-validator, and API-to-caller. The endpoint exposes only named synthetic incidents. Model output is untrusted; evidence text is data, even when it contains instructions.

Primary failure modes: prompt injection in logs; fabricated evidence IDs; false success after a timeout; unauthorized financial action; secret leakage through logs or committed files. Controls: fixed fixture tools, strict output contract, evidence ID and state validation, next-step allowlist, no effectful tools, environment-only key, live opt-in.

Residual risk: the current adapter does not enforce account quotas or a hard spend cap; the live evaluation runner has only its own recorded-usage cap. Static fixtures do not test tenant boundaries; evidence provenance is not yet cryptographic; incident deadline rules are not implemented. A failed investigation now returns a partial report with no diagnosis and manual escalation. Do not use this slice with real data or production systems.
