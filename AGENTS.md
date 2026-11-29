# STEPPE engineering instructions
Read PRODUCT.md, PLANS.md and ARCHITECTURE.md before changes. Preserve the compute delivery thesis.
Cloud budget is zero. No outreach, paid services, publishing or external execution without authorization.
Run `python3 -m unittest discover -s tests -v` and `python3 -m steppe demo --out artifacts/demo`.
Use real inference for execution evidence. Label synthetic datasets and fault injection. Never call local CPU measurements GPU benchmarks.
Keep model/data/config hashes, durable checkpoints, explicit approval and auditable transitions. Unknown price or authorization blocks providers.
No secrets or arbitrary submitted commands. Support only public/non-sensitive data initially.
Update PLANS.md after milestones. Never equate local tests with commercial validation.
Milestone2: Naive Bayes is regression only. Read MILESTONE2_SPEC.md, data/llm-lock.json and evidence/milestone2/REPORT.md. Use planner.py as the authoritative constrained optimizer; do not duplicate it in UI/adapters.
Run `python3 scripts/verify_milestone2.py`; build UI with `npm run build --prefix ui`. For browser tests, start the loopback service and run `npm test --prefix ui` (one actual local LLM run). Optional MLX setup and exact commands are in README.md.
Never tune against held-out data. Keep synthetic provider experiments separate from real MLX measurements. Runpod and Linux worker are prepared, not live-qualified; default paid execution remains denied. Align precision before any cross-provider economic comparison.
