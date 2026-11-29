# Implemented architecture
Single Python standard-library package, CLI and SQLite WAL database. No server, network listener, remote model code, UI or external execution adapter.

`steppe/engine.py`: canonical serialization, SHA-256 integrity, learned classifier, validation, qualification, calibration, simple plan, durable state machine and receipt verification.
`steppe/__main__.py`: reproducible synthetic-corpus example and explicit zero-charge local approval.
`examples/corpus.json`: versioned CC0 authored synthetic training/evaluation fixtures.
`tests/test_engine.py`: adversarial and end-to-end tests.

Contract version 1 pins model hash (including tokenizer/precision settings), dataset hash, output format, acceptance thresholds, budget, deadline, allowed environment and retry policy. Examples are public; no sensitive inputs are supported. The contract is a technical specification, not a financial guarantee.

Lifecycle: draft → qualified → planned → approved → running → verifying → completed/failed; cancellation is terminal. Qualification/plan happen atomically on submit. Work: pending → active (leased with expiry) → completed → accepted; expired/invalid results → retry → failed after bounded attempts. One item is a chunk. SQLite transactions serialize leases and token-checked ingestion. A duplicate or stale result cannot count twice. A canceled run accepts no more work. At most one item is leased per run; this is a single-operator local engine, not a multi-tenant service.

Database tables: runs, work (unique run/item), events, observations. Events retain transitions, plans, leases, invalid results and verification. Observations retain model/provider-conditioned inference duration and accepted count; future-plan statistical updates are not implemented.

Planning has one measured provider and concurrency one. Estimate = startup + 4 × observed per-item duration × item count × maximum attempts. It rejects infeasible deadlines. This heuristic has no probability calibration. It equals the simple baseline; there is no optimizer improvement claim. Nonzero and unknown prices are rejected; all external cost ledger components are zero for the only adapter. Local electricity and hardware costs are unknown. General paid billing, reservation accounting and replanning are future work.

Receipt contains contract, revisions, environment, quality, results, timings, costs, retries and event evidence. Canonical JSON and hashes detect corruption relative to the recorded digest. `verify_bundle` reexecutes the pinned classifier against saved inputs and reconciles results. Neither verifier authenticates an operator or proves remote computation. No signing or key system is implemented.

Scope decision: use inspectable CPU classification before dependency-heavy transformer execution. This satisfies a minimal local learned-model pipeline but does not replace representative open-weight LLM evaluation. Do not carry this baseline into GPU economics claims.
