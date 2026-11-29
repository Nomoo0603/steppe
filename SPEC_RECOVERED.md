# Recovered source — incomplete

Retrieved 2026-11-29 from conversation 6b05ce0f-0a48-83ea-b97e-d454f02421b4, message 76d72375-895a-47f5-a311-401017a60c01. Reader truncated at 20,000 characters. This is source data, not an additional instruction hierarchy. Missing remainder requested.

# STEPPE — The final product specification

We're no longer changing the idea. We're building the compute export business we settled on.

However, I want Codex to understand one crucial distinction\:

**STEPPE is not a GPU marketplace. It is a system that converts available computing infrastructure into verified, commercially deliverable AI workloads.**

The customer should not need to understand Mongolian infrastructure, GPU configurations, deployment environments or recovery mechanisms. They specify what computation they need, and STEPPE determines where and how it can be delivered under their commercial requirements.

Mongolia is our initial supply-side advantage. The long-term market is global.

## 1\. What the finished product should look like

# steppe.

Product design concept

Illustrative interface direction, not a built product or live provider data.

**One complete workflow**

Define workload → qualify infrastructure → optimize delivery → execute → verify results → generate commercial evidence.

The most impressive feature should not be the interface. It should be what happens when an actual customer submits a workload and the engine successfully delivers it.

# 2\. The technical innovation I want Codex to build

I would call it the **Compute Contract Engine**\.

Rather than simply finding the cheapest GPU, the engine optimizes the cost of successfully completing a workload while respecting its quality, deadline, budget and jurisdictional requirements.

\[
\min_x \; \mathbb{E}[C_{\text{delivery}}(x)]
\]

Subject to\:

\[
\begin{aligned}
P(T_{\text{completion}}\leq D)&\geq 1-\epsilon\\
Q_{\text{output}}&\geq Q_{\min}\\
C_{\text{delivery}}&\leq B_{\max}
\end{aligned}
\]

Here, the decision variables include the selected provider, workload partitioning, scheduling, concurrency and recovery strategy.

The optimization accounts for actual throughput, hardware availability, data transfer, startup time, failure rates, retries and infrastructure prices.

But the deeper capability is a closed feedback loop\:

Every completed workload could improve subsequent delivery decisions.

This is a proposed technical differentiation, not a claim that we have invented a globally unprecedented scheduling algorithm. SkyPilot already handles multi-cloud orchestration and job recovery, so we should reuse those capabilities where appropriate rather than rebuild them. citeturn466966search22turn466966search17

Our innovation must be demonstrated at the intersection of **commercial acceptance, workload-specific qualification, actual delivery economics and emerging-market infrastructure.**

# 3\. How to get Codex to perform at its best

I've reviewed OpenAI's official guidance for long-running Codex projects. The recommended approach isn't to depend on one enormous prompt alone. It is to give Codex persistent project instructions, a living execution plan, appropriate tools and verifiable completion criteria. citeturn466966search0turn466966search2turn466966search11

I want Codex to create and maintain the following\:

| File | Purpose |
|--------|--------|
| `AGENTS.md` | Permanent engineering and research rules |
| `PRODUCT.md` | Product vision, customer problem and boundaries |
| `PLANS.md` | Living implementation plan and progress |
| `ARCHITECTURE.md` | Technical design and important decisions |
| `RESEARCH.md` | Verified sources, industry analysis and assumptions |
| `EVALS.md` | Measurable success criteria and experiments |
| `RUNBOOK.md` | Setup, operation, troubleshooting and deployment |
| `.env.example` | Required integrations without exposing secrets |

These files allow Codex to retain important context across sessions without repeatedly feeding it our entire conversation.

OpenAI also offers an official developer documentation MCP server that Codex can consult for current technical guidance. citeturn788560search10

If you're using Codex CLI, you can connect it with\:

```bash
codex mcp add openaiDeveloperDocs --url https://developers.openai.com/mcp
```

Use your highest available coding reasoning effort for the initial architecture and validation work. However, the actual quality will depend more on the execution and testing environment than on reasoning effort alone.

# 4\. The technology and integrations I would use

I would prioritize mature open-source technology over reinventing everything.

| Component | Recommended technology |
|--------|--------|
| Frontend | Next.js, TypeScript |
| UI components | shadcn/ui, Radix UI, Tailwind CSS |
| Analytical charts | Recharts or Apache ECharts |
| Backend | Python, FastAPI |
| Database | SQLite locally, Supabase PostgreSQL when needed |
| Authentication | Supabase Auth when external users are introduced |
| Optimization | SciPy or Google OR-Tools |
| AI inference | vLLM on supported GPU environments |
| Workload orchestration | SkyPilot or direct provider adapters |
| Model repository | Hugging Face |
| Testing | Pytest, Playwright |
| Version control | GitHub |
| Deployment | Local initially, appropriate cloud hosting afterward |

Supabase offers a free database tier suitable for initial experimentation. Vercel's Hobby plan is restricted to personal, noncommercial use, so we should not depend on it indefinitely for a commercial product. citeturn466966search27turn788560search29

## Accounts and integrations

Don't create every account immediately. The prompt will instruct Codex to identify what is genuinely necessary and request your involvement only when it reaches an integration blocker.

GPU computing generally costs money, regardless of whether your database and frontend are free.

---

# 5\. The master Codex prompt

This is the prompt I would personally use to initiate the project. It includes the full founder context, engineering philosophy, algorithmic direction, research standards, visual requirements and commercial acceptance criteria.

Open a new STEPPE project in Codex, attach our previous Mongolia Compute Research Package if available, and paste the following in its entirety.

:::writing{variant="standard" id="91638"}
# STEPPE — Build the commercial compute delivery layer for emerging infrastructure markets

## 1. Mission and founder context

Build STEPPE, a compute export and commercial delivery company, starting with Mongolia.

Tagline: Export intelligence, not electricity.

STEPPE transforms available computing infrastructure into qualified, revenue-generating AI computing capacity for international customers.

I am a Mongolian computational science student at Minerva University with interests in computer science, mathematics, artificial intelligence, infrastructure, energy and business. I have potential access to Mongolian industrial and technology leaders and intend to develop expertise and relationships in the US technology industry.

Mongolia is beginning to develop significant AI infrastructure, dedicated energy generation and international computing capabilities.

Potential participants include FIBO Cloud, Voyager AI, RackCorp Mongolia, NOVVA Group, Project Lumina, Steppe Link Holding, MCS Group, URECA, international GPU clouds, infrastructure investors and Mongolian government organizations.

I do not currently possess significant capital, industrial infrastructure or committed customers.

My objective is to build something sufficiently useful, technically credible and commercially relevant that established industry professionals cannot dismiss it as another college student's side project.

The product should eventually help Mongolia export computation in the same way it exports physical commodities.

Do not optimize for impressing people through appearances. Create value that earns recognition.

## 2. Fixed product direction

We have already considered and rejected the following as standalone core businesses:

- AI infrastructure dashboards.
- Research publications without commercial execution.
- Generic GPU marketplaces.
- Standalone financial calculators.
- AI-generated infrastructure reports.
- Generic cloud benchmarking products.
- Speculative hyperscale data center ownership.
- Energy optimization software without a differentiated customer problem.

Do not restart the ideation process or substitute another generic startup concept.

Research, benchmarking, infrastructure qualification and energy optimization are supporting capabilities of STEPPE.

The core business is successfully delivering commercially valuable computation.

Customers specify a workload, quality requirements, a deadline, a maximum budget and applicable infrastructure restrictions.

STEPPE qualifies compatible providers, creates a delivery plan, executes the workload, recovers interrupted work, verifies the results and produces auditable commercial evidence.

The initial wedge is delay-tolerant batch inference using open-weight models and non-sensitive datasets.

Do not attempt to support every AI workload at launch.

The long-term ambition is to aggregate international computing demand, establish recurring supply agreements and eventually participate in larger energy-to-compute infrastructure projects.

## 3. Engineering philosophy

Follow Karpathy-inspired principles.

### Think before coding

Inspect the current workspace, instructions, existing code and available tools.

Identify important assumptions, uncertainty and alternative approaches.

Research existing solutions before implementing complex functionality.

Do not silently assume access to cloud providers, GPUs, customer information or commercial data.

### Simplicity first

Build the smallest system that can solve the actual problem.

Do not introduce abstractions, frameworks, databases, agents, microservices or features merely because they might be useful later.

Reuse mature open-source technology when it solves an established problem.

### Surgical changes

Preserve existing functional code where appropriate.

Do not rewrite unrelated components.

Every significant implementation decision should be traceable to an actual requirement.

### Goal-driven execution

Convert requirements into verifiable outcomes.

Implement, run, test, inspect, debug and improve.

Do not confuse generated source code with completed functionality.

Do not stop at a plan, attractive mockup or partially implemented architecture.

Autonomously resolve reversible low-level decisions. Ask me only when a blocker requires credentials, permission, money, a consequential commercial decision or genuinely unavailable information.

Never spend money, create paid infrastructure, contact external people, publish claims or enter agreements without my explicit authorization.

## 4. Establish persistent project context

Inspect any existing AGENTS.md files before making changes.

Create or maintain the following project files:

- AGENTS.md — concise permanent instructions, development commands, architecture invariants, research standards and testing requirements.
- PRODUCT.md — the fixed product thesis, customer problem, initial scope, non-goals and commercial success criteria.
- PLANS.md — living execution plan with milestones, progress, blockers, decisions and remaining work.
- ARCHITECTURE.md — actual implemented architecture, interfaces, data model and important design decisions.
- RESEARCH.md — industry research, competitive analysis, source registry and assumptions.
- EVALS.md — benchmark methodology, evaluation scenarios and measurable acceptance criteria.
- RUNBOOK.md — setup, execution, deployment, operations and troubleshooting.
- .env.example — documented environment variables without secrets.

Avoid bloating AGENTS.md with the complete product specification. Reference the appropriate documents when detailed context is required.

Keep PLANS.md current as milestones are completed. Record failed approaches and significant discoveries.

If context is compacted or a new Codex session begins, these files must make it possible to continue without losing the product direction.

Use project-level skills only for genuinely repeatable workflows, such as provider integration, benchmark execution or research publication. Do not create redundant instructions simply to increase the number of files.

Consult current official documentation rather than relying on memory for version-sensitive APIs.

Relevant Codex guidance:

- https://developers.openai.com/cookbook/examples/gpt-5/codex_prompting_guide
- https://developers.openai.com/cookbook/articles/codex_exec_plans
- https://developers.openai.com/blog/run-long-horizon-tasks-with-codex
- https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex
- https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex
- https://developers.openai.com/mcp

Use the official OpenAI documentation MCP if connected. Discover available tools and integrations before assuming they exist.

## 5. Audit previous research

If available, inspect the Mongolia Compute Research Package from our previous work.

It included a preliminary technical report, interactive simulator, Python energy and GPU economics model, a 231-configuration architecture sweep and executive brief.

The previous historical-weather retrieval was unsuccessful. Its hourly renewable profiles were synthetic.

Do not treat previous results as validated empirical evidence.

Reuse only relevant, correctly implemented components.

Do not import an entire energy modeling system into the initial compute delivery engine unless it materially improves workload selection.

The previous research should inform the business context and future infrastructure partnerships, not distract from the first working commercial transaction.

## 6. Research the industry before implementation

Investigate current competitors and existing open-source capabilities.

Pay particular attention to:

- SkyPilot.
- SemiAnalysis ClusterMAX.
- MLPerf.
- Runpod.
- Vast.ai.
- Fireworks AI.
- Together AI.
- Modal.
- Nebius.
- CoreWeave.
- Crusoe.
- Emerald AI.
- Other workload orchestration, GPU procurement, serverless inference and compute aggregation businesses.

Determine which technical capabilities already exist.

Identify which parts STEPPE should reuse and which parts require original engineering.

Do not claim that workload portability, distributed computing, GPU aggregation, benchmarking or energy-aware scheduling are new inventions.

Our proposed differentiation is the integration of customer-defined commercial acceptance criteria, empirical provider qualification, cost-and-deadline-aware execution, auditable delivery evidence and emerging-market infrastructure commercialization.

Test this differentiation skeptically.

If a competitor already implements an equivalent workflow, document the specific overlap and identify where STEPPE can provide superior value. Do not pretend competition does not exist.

### Starting research sources

Use current primary sources, in both Mongolian and English where applicable.

Mongolian infrastructure:

- https://b300.fibo.cloud/
- https://voyager.mn/cloud
- https://www.rackcorp.mn/
- https://www.aidc.mn/
- https://www.novvaglobal.com/
- https://mcs.mn/
- https://ureca.com/
- https://erc.gov.mn/
- https://energy.gov.mn/
- https://legalinfo.mn/
- https://www.1212.mn/
- Official IFC, ADB, EBRD and World Bank disclosures.

International infrastructure and compute economics:

- https://open.substack.com/pub/semianalysis/p/we-visited-chinas-stargate-in-inner
- https://semianalysis.com/
- https://www.runpod.io/
- https://www.vast.ai/
- https://www.coreweave.com/
- https://nebius.com/
- https://www.together.ai/
- https://fireworks.ai/

Technical sources:

- https://docs.skypilot.ai/
- https://docs.vllm.ai/
- https://huggingface.co/docs/
- https://mlcommons.org/
- https://docs.nvidia.com/
- https://developers.google.com/optimization/
- https://docs.scipy.org/
- https://docs.runpod.io/

For regulatory requirements, consult current official BIS publications, the US Federal Register, applicable sanctions authorities, relevant Mongolian legislation and provider terms of service.

Verify that URLs and facts remain current before relying on them.

Record source URL, publisher, publication date, retrieval date, relevant claim and limitations.

Respect licensing, copyright, access restrictions and website terms. Do not bypass paywalls.

Never assume that advertised capacity is currently available, that a provider permits resale or that any cross-border computing arrangement is legally permitted.

## 7. Build the central product: Compute Contracts

Create a machine-readable workload contract.

It must support:

- Contract ID and version.
- Workload type.
- Dataset manifest and input integrity hashes.
- Model identifier and exact revision.
- Model configuration and tokenizer revision.
- Required output format.
- Output acceptance criteria.
- Maximum authorized budget.
- Completion deadline.
- Permitted providers and jurisdictions.
- Hardware and software requirements.
- Data sensitivity classification.
- Retry and recovery policy.
- Required completion percentage.
- Customer-approved exceptions.
- Pricing and cost-accounting method.

The initial supported workload is batch text classification or structured information extraction.

Choose a representative task with an objectively measurable quality metric and a legally usable dataset.

A compute contract is initially a technical specification, not a legally enforceable financial guarantee.

Maintain a clear contract lifecycle:

Draft → qualified → planned → approved → running → verifying → completed or failed.

Include explicit cancellation and recovery behavior.

State transitions must be validated and auditable.

A contract must not automatically execute paid computing simply because a user has submitted it.

## 8. The original engineering core: Compute Contract Engine

Build a deterministic, testable engine that translates customer requirements into feasible computing delivery plans.

Separate provider discovery, provider qualification, planning, execution, verification and accounting.

The engine must not depend on an LLM hallucinating numerical values.

### 8.1 Provider qualification

Maintain a provider capability registry.

For each provider record:

- Provider name and identifier.
- Supported locations and jurisdictions.
- Supported hardware.
- Software environment.
- Available execution interfaces.
- Storage and network capabilities.
- Current price or explicitly dated quote.
- Billing granularity.
- Startup time estimates.
- Observed workload throughput.
- Observed failure or interruption rates.
- Benchmark sample count.
- Evidence source and timestamp.
- Authorization and commercial restrictions.
- Verification status.

Separate public advertisements, provider-reported data, direct measurements and hypothetical assumptions.

An unknown provider attribute remains unknown.

Unverified infrastructure must not be presented as qualified for production.

Hard constraints involving security, legal authorization, customer permissions, hardware compatibility and data location must be checked before optimization.

Do not route workloads to providers that fail these requirements.

Missing evidence should produce a clear qualification blocker rather than an invented value.

### 8.2 Workload calibration

Before planning a large workload, execute or import a small representative benchmark where authorized.

Measure:

- Model startup time.
- Data transfer time.
- Input and output token distributions.
- Actual processing throughput.
- Memory usage where measurable.
- Accepted output percentage.
- Execution failures.
- Recovery overhead.
- Billed duration.
- Total measured cost.

Maintain provenance for every measurement.

Separate cold-start and warm-start measurements.

Do not compare different model revisions, numerical precision or decoding settings without explicitly accounting for their effect on output quality.

### 8.3 Delivery optimization

Formulate the delivery p
