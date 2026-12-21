# STEPPE — Milestone 2: Build the actual intelligence engine

Continue from the existing STEPPE repository at commit `6d9cd82`.

Do not restart the project, change the business direction or rebuild working components unnecessarily.

## Current assessment

The initial foundation is accepted:

- Local learned-model execution.
- Six synthetic evaluation examples.
- Durable interruption recovery.
- Receipt integrity verification.
- Fourteen passing tests.
- Persistent project documentation.
- Zero external spending.

However, this is only a smoke test. A small CPU Naive Bayes classifier is not representative of STEPPE's target AI workloads, and it does not establish commercial differentiation.

The next milestone must substantially close the gap between a basic job execution system and a serious compute delivery product.

## 1. Restore the missing specification

Section 8.3 of the original specification was truncated.

Restore the following requirements in the appropriate project documentation.

STEPPE's delivery optimization engine must select eligible providers, worker counts, workload partitioning, execution schedules and recovery strategies to minimize total cost per accepted unit of computation while satisfying:

- Maximum authorized expenditure.
- Completion deadline.
- Output acceptance requirements.
- Provider capacity and concurrency constraints.
- Hardware and software compatibility.
- Data jurisdiction and authorization restrictions.
- Operational reliability requirements.

Account for startup overhead, throughput, billing granularity, data transfer, failures, retries, checkpointing and uncertainty.

Separate measured inputs from assumptions.

Return infeasible when requirements cannot be satisfied. Never manufacture a feasible recommendation.

Use transparent enumeration or simple heuristics first. Introduce mathematical optimization libraries only where they demonstrably improve the solution.

Verify small problems against exhaustive enumeration.

## 2. Replace the toy workload with genuine LLM inference

Preserve Naive Bayes as a lightweight regression fixture, but stop treating it as the flagship demonstration.

Inspect the available Apple Silicon development environment, including memory and supported runtimes.

Select a small, appropriately licensed open-weight language model that can actually execute locally.

Evaluate suitable technologies such as MLX, llama.cpp and Hugging Face Transformers using current official documentation. Choose the simplest reliable option.

Pin the model revision, tokenizer, inference configuration and relevant dependencies.

Select a meaningful public dataset for batch classification or structured information extraction.

Use a held-out evaluation set with at least 100 examples where practical. Increase the sample size if local performance permits.

Do not train on or tune against the held-out evaluation examples.

Measure:

- End-to-end completion time.
- Cold-start overhead.
- Input and output token counts.
- Processing throughput.
- Output quality.
- Invalid output rate.
- Memory consumption where available.
- Recovery overhead.

Use actual model inference.

Do not substitute generated or hardcoded outputs.

Do not confuse zero external spending with zero economic computation cost.

## 3. Implement the Compute Contract Engine

This is the central engineering capability of STEPPE.

Implement a deterministic planning engine with the following execution flow:

Contract → Qualification → Calibration → Planning → Execution → Replanning → Verification → Receipt.

A contract specifies the workload and commercial acceptance requirements.

Qualification eliminates unauthorized, incompatible or otherwise ineligible providers.

Calibration supplies observed performance measurements.

Planning produces a feasible execution strategy.

Execution tracks actual performance, accepted work and incurred costs.

Replanning adjusts the remaining strategy when observed conditions materially differ from expectations.

Verification determines whether the contract was satisfied.

The receipt provides auditable evidence.

Keep these responsibilities logically separate without introducing unnecessary microservices.

## 4. Implement adaptive cost-and-deadline-aware scheduling

Start with a transparent, explainable algorithm.

The engine should:

1. Determine eligible execution environments.
2. Estimate completion time and total cost using measured throughput and explicitly labeled assumptions.
3. Evaluate feasible workload allocation strategies.
4. Select the lowest-cost feasible strategy.
5. Execute using durable, independently identifiable workload chunks.
6. Observe actual throughput, failures and costs.
7. Recalculate the remaining plan when necessary.
8. Recover incomplete work without duplicating accepted outputs.
9. Stop safely when the remaining authorized budget or deadline makes completion infeasible.

Where insufficient data prevents reliable probabilistic estimates, use conservative scenario bounds rather than invented statistical guarantees.

Test the optimizer against:

- Cheapest advertised hardware.
- Fastest eligible provider.
- Cheapest estimated completion.
- Single-provider execution.
- Non-adaptive scheduling.
- Exhaustive reference solutions for small problems.

Build controlled scenarios involving slowdowns, interruptions, unequal provider prices, limited concurrency and different startup costs.

Synthetic provider scenarios are acceptable for algorithm validation but must be clearly separated from measured infrastructure performance.

Do not claim global algorithmic novelty without evidence.

Our technical differentiation is the integration of commercial acceptance criteria, empirical calibration, adaptive execution and verifiable delivery evidence.

## 5. Demonstrate why STEPPE is useful

Produce an actual experiment that answers:

When does choosing the cheapest advertised computing resource result in more expensive or unsuccessful workload delivery?

Demonstrate whether STEPPE can avoid that outcome.

Compare baseline strategies against STEPPE under identical workload requirements.

Measure:

- Cost per accepted output.
- Completion time.
- Deadline attainment.
- Quality acceptance.
- Work lost due to failures.
- Recovery overhead.
- Budget violations.

If STEPPE does not outperform a simpler strategy, investigate why and retain the simpler strategy wherever appropriate.

Do not optimize benchmark scenarios solely to manufacture favorable results.

## 6. Build the first exceptional product workflow

After the execution engine works, build a professional interface backed by actual functionality.

The primary user journey must be:

Create compute contract → Compare delivery plans → Approve execution → Monitor actual progress → Inspect verified receipt.

Use appropriate open-source components from shadcn/ui, Radix UI, or comparable reputable libraries.

Design references: Linear, Stripe, Vercel and professional infrastructure management tools.

Make the interface precise, restrained, information-dense and operationally credible.

Use real execution events, real measurements and actual state transitions.

Clearly distinguish local execution, simulated planning scenarios, researched providers and verified external infrastructure.

Do not create fake GPU availability, fake customers, fake transactions, simulated live metrics or decorative charts.

Inspect the actual interface using browser testing tools and screenshots. Refine its visual quality and interaction behavior.

Do not spend time on a marketing landing page before the core application works.

## 7. Prepare external infrastructure integration

Investigate the current official APIs and economics of suitable international GPU providers.

Choose one economical reference provider, not five incomplete integrations.

Implement and test its adapter without incurring costs.

Prepare a portable authorized Linux GPU worker for future deployment with Mongolian infrastructure partners.

Investigate FIBO Cloud, Voyager AI and other suitable Mongolian providers using current primary sources.

Do not fabricate API access or infrastructure availability.

Identify exactly what is required from me to conduct a real external benchmark.

Provide setup links, required permissions, estimated total spending, spending limitations and the purpose of each integration.

Default spending remains zero until explicitly approved.

Do not introduce Supabase or other hosted services until the execution architecture actually requires them.

## 8. Repository and persistent context

Respect existing AGENTS.md and project documentation.

Keep PLANS.md updated, but prioritize implementation over documentation volume.

The prior research package is optional for this milestone. Its absence must not block the core engine.

Preserve working components and tests.

Prepare the repository for a private GitHub remote. Do not publish or connect a remote without the necessary authorization.

Commit coherent milestones and maintain a clean working tree.

## 9. Definition of done

This milestone is complete when:

- Genuine local LLM inference has been executed.
- A meaningful held-out dataset has been evaluated.
- The planning engine can select and reject execution strategies.
- Adaptive execution and recovery have been demonstrated.
- Numerical results have been independently validated.
- Optimization has been compared against simple baselines.
- Real execution generates a verifiable compute receipt.
- The main application workflow functions end to end.
- The UI has been inspected and refined.
- The external GPU adapter is prepared and tested as far as available permissions permit.
- All existing and new relevant tests pass.
- Measured results, synthetic experiments and future capabilities are explicitly separated.

## 10. Execution philosophy

Follow Karpathy-inspired principles:

Think before coding. Simplicity first. Surgical changes. Goal-driven execution.

Do not respond with another long proposal.

Inspect the repository, update the execution plan, implement the achievable milestones, run the experiments, inspect the results and improve the system.

Only request my involvement when genuinely blocked by credentials, infrastructure permissions, financial authorization or consequential decisions.

At completion, provide actual benchmark results, test results, application screenshots, reproduction instructions, unresolved limitations and the single most valuable next action.

Our objective is not to demonstrate that a college student can build an AI application.

Our objective is to establish the technical foundation of a company capable of delivering commercially valuable computation across infrastructure providers.

Begin.
