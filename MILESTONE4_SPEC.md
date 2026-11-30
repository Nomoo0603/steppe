# STEPPE — Milestone 4: Mongolian infrastructure pilot and commercial validation

Continue from commit `cd0eb0e` in the private `Nomoo0603/steppe` repository.

Milestone 3 is accepted as preliminary independent NVIDIA validation.

We have demonstrated:

- Real NVIDIA execution.
- 91% accuracy on 100 unique Banking77 inputs.
- Identical predictions to the local reference.
- Approximately 1.8% warm execution overhead.
- Checkpoint replay without additional model calls.
- 56 passing tests.
- Successful reported infrastructure teardown.
- $0.151616 observed account-credit consumption, pending final itemized billing.

These results demonstrate engineering feasibility, not commercial superiority.

## Objective

Transition STEPPE from an independently developed technical prototype into a product being evaluated by actual infrastructure providers and prospective customers.

Do not add unrelated features, rebuild the architecture or change the business direction.

## 1. Freeze and audit the reference release

Preserve the successful NVIDIA experiment as a reproducible reference release.

Verify the evidence artifacts, timing calculations, model hashes, rejected first run, attention-overflow correction, recovery behavior and billing status.

Reconcile final itemized billing when available.

Clearly distinguish unique evaluation inputs from repeated executions.

Do not claim production reliability or statistical significance from the small experiment.

Ensure temporary credentials can be safely revoked after use.

## 2. Make STEPPE genuinely provider-ready

Prepare the smallest secure deployment package that an authorized Mongolian infrastructure engineer can execute.

The provider should not need to:

- Grant unrestricted administrative access.
- Install a complex control plane.
- Expose an inbound public service.
- Supply sensitive customer data.
- Connect their production environment to an untrusted external system.

Prefer an operator-controlled execution method.

Create a documented preflight check, pinned workload, bounded execution procedure, evidence export and cleanup procedure.

Preserve compatibility with the existing NVIDIA reference benchmark.

## 3. Prepare an exceptional FIBO demonstration

Update the existing FIBO pilot proposal with the actual NVIDIA results.

Prepare three external-facing materials:

A. A one-page executive brief explaining the commercial problem, demonstrated capability, proposed experiment and potential benefit to FIBO.

B. A technical appendix for FIBO engineers containing exact workload requirements, security boundaries, execution commands, acceptance criteria and cleanup instructions.

C. A polished, five-minute demonstration of the existing STEPPE application using actual NVIDIA execution artifacts.

The demonstration should show the compute contract, workload execution, output verification, measured overhead, recovery and auditable receipt.

Make the materials understandable without granting access to the private repository.

Remove all unsupported claims and unnecessary internal implementation details.

Do not disclose credentials, infrastructure secrets or sensitive account identifiers.

## 4. Design the Mongolian comparative experiment

Compare the same pinned workload on the international reference environment and an authorized Mongolian provider.

Measure:

- Accepted-output throughput.
- Output quality and consistency.
- Startup and initialization overhead.
- Data transfer time and cost.
- Actual provider charges.
- Operational effort.
- Recovery performance.
- Cost per accepted workload unit.

If GPU hardware differs, account for that difference explicitly.

Separate hardware performance from geographical, operational and commercial effects.

Do not claim that differences are caused by Mongolia's energy prices unless supporting evidence exists.

Calculate the maximum commercially viable supplier price under realistic competing service prices and STEPPE's attributable operating costs.

Identify whether Mongolia's potential advantage is price, available capacity, specialized service, or another measurable property.

The experiment must remain useful even if Mongolia is not competitive.

## 5. Validate international demand in parallel

Research potential early customers for delay-tolerant, objectively verifiable AI workloads.

Focus on companies or research teams already spending money on batch inference, structured extraction, model evaluations or similar portable workloads.

Identify a small number of credible prospective customers and their existing alternatives.

Determine what measurable price, availability or operational advantage would justify switching.

Prepare a concrete paid-pilot offer with bounded workload size, quality requirements, pricing assumptions and acceptance conditions.

Do not fabricate customer interest or assume that companies will switch providers.

Do not send outreach without authorization.

## 6. Commercial readiness

Build a simple unit economics model using actual measured performance, verified supplier quotations where available and explicitly labeled assumptions.

Account for infrastructure charges, transfer, storage, retries, human operating effort, customer support and contribution margin.

Investigate applicable provider terms, cross-border computing restrictions, resale permissions, data handling and export-control requirements.

Do not treat technical feasibility as legal or commercial authorization.

## 7. Definition of done

Complete the preparation necessary to approach an actual Mongolian infrastructure provider.

Deliver:

- Updated FIBO executive brief.
- Provider-ready technical deployment package.
- Five-minute product demonstration.
- Comparative experiment protocol.
- Evidence-based commercial break-even analysis.
- Personalized FIBO outreach message.
- Initial international customer-discovery plan.
- Exact remaining permissions and external dependencies.

No additional GPU spending, outreach, publication or deployment is authorized by this prompt.

Do not spend another iteration adding features simply because they are technically interesting.

Follow existing AGENTS.md and Karpathy-inspired engineering principles.

The next milestone cannot be marked commercially complete until an actual external partner participates.

Our success metric is no longer software development progress. It is whether STEPPE can convert real infrastructure into economically valuable, internationally deliverable computation.

Proceed.
