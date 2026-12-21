# STEPPE — Milestone 3: From local prototype to real infrastructure validation

Continue from the existing STEPPE repository at commit `e0f89ee`.

Milestone 2 is accepted as an engineering prototype.

Do not restart the project, change the business direction or introduce another major architecture.

The reported results are:

- Qwen 1.5B real inference.
- 91% accuracy on 100 held-out Banking77 examples.
- Reproducible local execution.
- Durable recovery and verifiable receipts.
- 28 Python tests and 2 browser tests passing.
- STEPPE completed 17/17 synthetic scenarios versus 16/17 for non-adaptive scheduling.
- Runpod adapter mock-tested.
- NVIDIA execution remains unverified.

The marginal improvement over competent scheduling baselines is not sufficient evidence of differentiation.

Our next objective is real infrastructure validation and commercial relevance, not additional features.

## 1. Audit the existing implementation

Inspect the actual code, evidence, tests and UI.

Identify any weaknesses that could invalidate an external benchmark.

Pay particular attention to:

- Model revision and inference precision alignment.
- Benchmark reproducibility.
- Actual versus estimated billing.
- Worker security and authorization.
- Recovery correctness.
- Duplicate output prevention.
- Measurement boundaries.
- Container compatibility with Linux x86-64 and NVIDIA CUDA.

Fix only consequential deficiencies.

Do not spend the session rewriting working components.

## 2. Prepare the first real NVIDIA experiment

Use the existing Runpod integration.

Consult current official documentation and live pricing before selecting hardware.

Choose the least expensive suitable NVIDIA GPU.

Prepare a compatible execution environment using the same model revision, tokenizer, dataset and equivalent inference settings as the local reference.

Where exact numerical precision cannot be matched, document the difference and run quality-equivalence checks.

Build and validate the NVIDIA-compatible container to the extent the available environment permits.

Do not claim GPU compatibility based solely on an ARM container smoke test.

Provide me with:

- The exact account or API credential required.
- Direct setup instructions.
- Proposed GPU and maximum acceptable hourly price.
- Expected total experiment cost.
- Required account funding.
- Runtime and spending controls.
- Cleanup procedure.

Propose an initial total experiment budget of $5–10 or less where feasible.

Do not spend anything until I explicitly authorize the experiment.

Implement automatic cleanup, timeout controls and verification that no billable resources remain afterward. Account for storage charges and other residual costs.

## 3. Conduct a meaningful comparative experiment

After authorization, execute a genuine NVIDIA workload.

Retain Banking77 for reproducibility, but add one larger, commercially representative batch workload if the budget permits.

Use public, legally usable data and pinned model versions.

Compare:

1. Direct inference using a mature runtime.
2. A competent existing orchestration or managed-job baseline.
3. STEPPE's contract-aware execution engine.

Investigate SkyPilot, vLLM and other relevant existing tools before selecting the baseline.

Do not intentionally handicap competitors.

Measure:

- End-to-end completion time.
- Cold-start and warm-start overhead.
- Accepted output quality.
- Actual billed cost.
- Cost per accepted output.
- Throughput.
- Recovery overhead.
- Engineering and deployment effort.

Clearly distinguish controlled fault injection from naturally occurring infrastructure failures.

Report sample sizes and limitations.

Do not claim production reliability from a small experiment.

## 4. Establish the actual differentiator

The business is not another GPU scheduler.

STEPPE must demonstrate commercial workload delivery across infrastructure providers with measurable acceptance criteria.

Investigate whether our strongest differentiation is:

- Customer-defined executable compute contracts.
- Provider-independent workload qualification.
- Cost and deadline-aware adaptive execution.
- Verified commercial delivery receipts.
- Integration of otherwise difficult-to-access infrastructure.

Determine which combination produces measurable value beyond existing systems.

If existing software performs equally well, reuse it rather than creating unnecessary competing infrastructure.

Do not change STEPPE's business direction. Refine its technical implementation around evidence.

## 5. Prepare the Mongolia pilot

Build a genuinely portable, secure NVIDIA worker deployment package suitable for an authorized infrastructure partner.

Research FIBO Cloud, Voyager AI and other relevant Mongolian providers using current primary sources.

Determine their actual publicly documented capabilities and available integration methods.

Prepare:

- A concise provider onboarding guide.
- Hardware and software requirements.
- A security and data-handling explanation.
- A bounded benchmark protocol.
- A clear explanation of the potential commercial benefit to the provider.
- A personalized one-page pilot proposal.

The proposal should request access to one GPU for a limited comparative experiment.

Do not fabricate provider APIs, available capacity, partnerships or authorization.

Do not send external messages without my permission.

## 6. Upgrade the demonstration experience only where needed

Preserve the existing working UI.

The demonstration must make the following immediately understandable:

- What computation was requested.
- Which provider was selected and why.
- How much it actually cost.
- Whether the output met the contract.
- How competing execution methods performed.
- What happened when execution was interrupted.
- Which evidence is measured, synthetic or unverified.

Build a professional comparative execution report and an inspectable Compute Receipt.

Avoid generic dashboards, fabricated activity and unnecessary marketing pages.

Inspect real browser screenshots and improve consequential visual deficiencies.

## 7. Commercial evidence

Generate a preliminary research publication from actual experiments.

Working title:

STEPPE Compute Export Experiment — International Reference Baseline

Do not use a title suggesting Mongolian infrastructure has been tested until that experiment actually occurs.

Prepare a concise executive summary showing what has been demonstrated, what remains unknown and why a Mongolian infrastructure provider might benefit from participating.

The goal is to secure one real infrastructure design partner, not collect compliments about our software.

## 8. Repository

Prepare the project for private GitHub hosting.

Ask for authorization before creating or connecting the remote.

Verify that no secrets, restricted model artifacts or unnecessary large files are committed.

Maintain the existing project instructions and update PLANS.md.

## Definition of done

Complete every achievable task before requesting my involvement.

This milestone requires:

- A validated NVIDIA execution environment.
- A real external GPU experiment once authorized.
- An honest comparison against competent alternatives.
- Actual usage and cost evidence.
- Reproducible benchmark artifacts.
- A provider-ready Mongolian worker deployment package.
- A professionally prepared infrastructure pilot proposal.
- Updated tests and documented limitations.

Do not present mocked integration tests as real infrastructure validation.

Do not add features without a demonstrated requirement.

Follow Karpathy-inspired principles: think before coding, simplicity first, surgical changes and goal-driven execution.

Our next success metric is no longer the number of passing tests.

It is whether STEPPE can deliver useful computation on independent infrastructure and produce commercially meaningful evidence.

Begin with the implementation audit and complete the zero-cost preparation. Then request only the credentials and bounded spending authorization genuinely required.
