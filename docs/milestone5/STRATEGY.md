# STEPPE Milestone 5: proof of delivery for a compute nation

30 November 2026. Strategy and zero-cost local work, opened by the user after the Milestone 4 closeout. Authorizes no spending, outreach, publication or deployment.

## The thesis in one line

**Mongolia is selling kilowatt-hours it does not have at peak. Buyers pay for trusted GPU-hours. Compute that steps aside for the peak and proves its results connects the two, and STEPPE has already built the core of it.**

"Export intelligence, not electricity" was the right slogan. This milestone gives it numbers and a mechanism.

## Why now

- On 25 August 2026, at COP17 in Ulaanbaatar, Mongolia signed ten non-binding MoUs covering about **863 MW** of prospective data-centre capacity. That is about 47% of the country's 1,836 MW installed capacity. Early reporting said 54% against an older ~1.6 GW figure. The pitch was branded "Sovereign by Design", with a reported official claim of power below 4 cents/kWh. Up to $2B was presented as available for eligible green projects. Parliament still has to pass the Data Law.
- In the same country, more than 20% of electricity is imported, over 400 MW of demand already goes unmet, Ulaanbaatar has winter blackouts, and existing facilities are described as Tier II.
- Suppose every announced megawatt hosted B300-class accelerators. Under this model's assumptions that would be about **430,000 GPUs and ~$21B of hardware, roughly 11 times the $2B headline**. This is an upper-bound illustration (`scale_check` in `evidence/milestone5/site-economics.json`). The MoUs may include other loads.

What matters now is the gap between announced capacity and capacity that is contracted, financed and busy. Every MoU partner, lender and anchor buyer must answer one question: *will this capacity deliver work that international buyers accept and pay for?* No neutral instrument exists to answer it.

## Finding 0: Mongolia cannot power 863 MW of ordinary data centres. It can power compute that steps aside.

Sources and derivations: `data/mongolia-grid-facts.json` and `scripts/grid_flex_study.py` (`evidence/milestone5/grid-flex.json`). All figures are secondary reporting; verify before external use.

- Installed capacity is about **1,836 MW** (September 2026). Last winter's peak was **1,803 MW**, with no reserve and a 227 MW deficit after plant accidents. The projected 2026–27 peak is **1,956 MW**, 120 MW above installed capacity, with imports covering the gap. Peak demand grew by about 153 MW in one winter.
- 863 MW of always-on data centres would add **47%** of installed capacity to the peak. Thermal Power Plant No. 5 (300 MW, listed for 2028–29) would cover 35% of that, and household growth needs it first.
- The grid operator has curtailed wind and solar it could not absorb, and paused new projects (2022 report; current figures not found).

The shortage is concentrated in winter evenings. STEPPE's chosen wedge is delay-tolerant batch work with durable checkpoints and a deadline planner, which is exactly the load that can step aside. `steppe/gridflex.py` schedules jobs that pause at a checkpoint during a peak window and resume afterwards. A year-long fleet simulation uses a synthetic workload: 200 GPUs, about 48 GPU-hour jobs, 24-hour deadlines and a 2-minute reload per resume.

| Capacity sold | No shutdowns | Dec–Jan 18:00–21:00 (186 h/yr) | Nov–Feb 17:00–22:00 (600 h/yr) |
| ---: | ---: | ---: | ---: |
| 70% | 100% | 100% | **100%** |
| 75% | 100% | 100% | 99.55% |
| 80% | 100% | 100% | 87.8% |
| 85% | 100% | 99.98% | 64.9% |

At the 70% utilization the economics assume, the fleet shuts down every winter evening and still delivers every job on time, with checkpoint reloads costing 0.05% of the work. Above about 75%, winter becomes the binding constraint. That shapes pricing: sell less capacity in winter and more in summer. Interactive serving would lose those hours outright, which is why batch comes first.

> **Mongolia's grid problem is a peak problem. Batch AI that steps aside for the peak turns it into a scheduling problem, and STEPPE already has the scheduler, the checkpoints and the proof.**

How many megawatts fit is a data question. `gridflex.curtailment_headroom` implements the curtailment-enabled headroom method of the Duke Nicholas Institute's 2025 study ("Rethinking Load Growth", about 98 GW of US headroom at 0.5% curtailment) and is tested against brute force. Given one year of hourly Mongolian load and available capacity, it returns the flexible megawatts at 0.5%, 1% and 2% curtailment. That data request is the natural first conversation with the National Dispatching Center or the Ministry of Energy.

## Finding 1: power is not the moat. Utilization and cost of capital are, and both depend on trust.

`scripts/site_economics.py` computes the cost per *utilized* GPU-hour from capital recovery, other operating cost and electricity. All inputs are labelled scenario assumptions. The official 4¢ claim is used as stated, not verified.

| Reference market power | Reference cost / GPU-h | Mongolian power + cooling advantage | Erased by lower utilization of | Or by a financing rate of |
| --- | ---: | ---: | ---: | ---: |
| $0.08/kWh | $2.98 | $0.11 (3.6%) | 2.6 points | 10.0% (vs 8%) |
| $0.15/kWh | $3.14 | $0.27 (8.7%) | 6.3 points | 12.9% (vs 8%) |

The result holds across a 36-point sensitivity grid: capex $35–65k per GPU, 1.2–2.2 kW, 3–5 year life, both power prices. Across that grid the advantage is **1.6–16% of GPU-hour cost**. It is erased by **1–12 utilization points** or a **9–17% cost of capital**. Ten points of lower utilization cost 1.7–4.3 times the entire electricity advantage. These claims are enforced by `tests/test_site_economics.py`.

> **Mongolia's entire electricity and cooling advantage is worth about three to six points of GPU utilization.**

Utilization depends on whether buyers commit work. Cost of capital depends on whether lenders believe the capacity will be used. Both are trust variables. So the highest-leverage move for Mongolian compute is not cheaper power. It is making Mongolian compute **verifiable**, so buyers commit and lenders price less risk.

Bandwidth is not the constraint for batch work either. One million items of the measured workload is about **157 MB**, roughly 12 seconds at 100 Mbps. The same items take about **6.2 hours** of GPU time at the measured RTX 2000 Ada rate, extrapolated linearly. Batch evaluation, classification and synthetic-data generation are compute-bound. Interactive serving is a different market.

## Finding 2: buyers do not have to trust a new datacenter. They can check it.

`steppe/audit.py` implements commit-then-audit acceptance:

1. Before execution, the contract fixes the input hashes, model and runtime hashes, sample size, mismatch allowance and a hash of a secret buyer nonce.
2. The provider runs the batch and publishes a Merkle root over every (id, input hash, output) record.
3. The buyer reveals the nonce. The sample comes from SHA-256(contract, root, nonce), so the provider cannot predict it and the buyer cannot steer it.
4. The provider opens the sampled leaves with proofs, and a trusted reference re-executes them.

Run on STEPPE's **real saved outputs** (`scripts/audit_demo.py`, `evidence/milestone5/audit-demo.json`):

| Case | Evidence | Decision |
| --- | --- | --- |
| Corrected NVIDIA RTX 2000 Ada run audited against the Apple M2 MLX reference | measured | ACCEPT: 4 runs × 100 items, 0 disagreements across two vendors, runtimes and batch sizes |
| Original native-FP16 NVIDIA run (attention overflow) | measured, rejected in Milestone 3 | REJECT: 10 of 10 sampled items wrong |
| Provider changes a sampled answer after committing | synthetic fault injection | REJECT: Merkle proof fails |
| Lazy provider answers 1/5/10/20 of 100 items without the model | synthetic | detected in 9%/40%/67%/89% of trials with only 10 samples, matching theory |

The realistic risk in a new datacenter is not a villain. It is the kind of silent fault our own first GPU run had. Format validation caught that one because the output was "!!!!". The audit also catches the dangerous kind: wrong answers that look valid.

At scale, auditing is cheap. To detect a 0.5% fault rate with 99% probability in a one-million-item batch, the reference re-runs **919 items, 0.09% of the batch**. Suppose any audited mismatch forfeits the batch payment. Then for a risk-neutral provider, silently skipping work has negative expected value even at that sample size (`deterrence_example`).

## The honest bottleneck this work exposed

Output-level auditing only works if honest hardware agrees with the reference. With a sample of 1,000 and zero mismatch allowance, an honest provider with a 0.1% cross-hardware disagreement rate is falsely rejected **63%** of the time. An allowance of 5 cuts that to 0.06%, but it also weakens detection. STEPPE's measured evidence is 0 disagreements on 100 unique items. That supports only a **≤2.95% upper bound (95%)**, which is too loose to set a commercial allowance.

So the most valuable next measurement is **cross-hardware agreement at scale**. The prepared 3,080-item, 77-class Banking77 workload (`data/expanded-workload-lock.json`) would be run on two GPU types against the reference. At the measured rate that is minutes of GPU time, well under $1. It needs a new, explicit user authorization.

## What STEPPE becomes

A **proof layer for new compute regions**, assembled from parts that now exist:

| Part | Status |
| --- | --- |
| Frozen qualification workload, exact artifact recreation, receipts | done, Milestones 2–3, real NVIDIA execution |
| Durable checkpoints and replay, billing reconciliation | done, Milestones 3–4 |
| Operator-controlled provider kit (no admin access, no inbound service) | done, Milestone 4 |
| Commit-then-audit acceptance with detection and deterrence math | **new: tested on real two-vendor outputs** |
| Site economics: what actually decides cost per GPU-hour | **new: scenario model with sensitivity grid** |

The product is a **Verified Compute Certificate**. For a provider, site and date it states: workload and runtime hashes, measured cross-hardware agreement, the audited fault bound, accepted throughput, all-in cost per accepted unit and recovery evidence. The first one issued from a Mongolian GPU is the headline.

## Prior art: say it before anyone else does

Verifiable inference is an active field. Examples are [TOPLOC](https://arxiv.org/abs/2501.16007) (activation hashing, Prime Intellect), [Verde with RepOps](https://arxiv.org/abs/2502.19405) (refereed delegation with bitwise-reproducible operators, Gensyn, used in [Judge](https://blog.gensyn.ai/introducing-judge/)) and cryptographic zkML. STEPPE claims no new cryptography. Those systems target decentralized networks and model internals. STEPPE answers a commercial question for a **region**: whether a buyer can sign for work from a new datacenter. Its answer combines a frozen contract, unpredictable sampling, real cross-vendor agreement data, receipts and site economics, and it works with any runtime. For long-form generation, where exact output match fails, TOPLOC-style checks are the natural plug-in.

Grid-flexible AI compute is not new either. Google reports about 1 GW of data-centre demand response with US utilities, built on shifting machine-learning work ([Google, 2026](https://blog.google/innovation-and-ai/infrastructure-and-cloud/global-network/demand-response-data-center-milestone/)). Emerald AI, with NVIDIA and EPRI's DCFlex initiative, cut a 256-GPU cluster's power by 25% for three hours in a Phoenix field trial ([arXiv:2507.00909](https://arxiv.org/abs/2507.00909)) and has since run further trials. STEPPE's distinct application is a country whose grid is structurally short at its winter peak, combined with verified delivery so that paused, distant compute can still be sold to international buyers. Treat Google and Emerald AI as validation and potential collaborators, not as something to compete with.

## Is this a breakthrough? Stated honestly

No single part is new. Grid-flexible AI compute (Google, Emerald AI), verifiable inference (TOPLOC, Verde), checkpointed batch execution and deadline scheduling all exist. What does not appear to exist, from the searches made, is the combination aimed at one commercial question: *can a country whose grid is short at its winter peak export AI work that buyers abroad will accept?* That rests on three things:
1. **Contract terms** that include the grid's peak windows and the buyer's audit secret.
2. **An engine** that honours both, durably.
3. **A certificate** a third party can verify.

The insight ("Mongolia's problem is a peak problem, and pausable, verifiable batch work turns it into a scheduling problem") is the strongest part. It becomes remarkable only with outside evidence: a megawatt number from real grid data, and a certificate from a Mongolian GPU.

## How the pieces now fit the existing system

| Existing part | What it now does for the strategy |
| --- | --- |
| `planner.py` (Compute Contract Engine) | Plans around peak windows; refuses deadlines a peak would break |
| `engine.py` and `llm.py` durable engines | Pause at the grid signal or contract window, survive process exit, resume without repeating work, and record auditable pause and resume events |
| Receipts and `verify_receipt` | Carry a Merkle commitment to every output; reject a receipt showing work during a pause |
| `audit.py` | Samples and verifies against the receipt's commitment, with independent re-execution by the buyer |
| NVIDIA evidence and worker | The real cross-hardware agreement and checkpoint-replay results behind the certificate |
| `delivery.py` (new) | Runs everything above as one delivery that ends in a Verified Compute Certificate |

## How people will actually react

| Audience | Likely first reaction | What would change it | What STEPPE shows |
| --- | --- | --- | --- |
| Ministry, National Data Center, MoU teams | "We have MoUs; why do we need this?" Some may dislike "power isn't the moat". | MoUs must turn into financed contracts, and lenders and anchor tenants will ask for evidence. | The utilization finding framed as the lever Mongolia controls, plus the certificate as a due-diligence instrument |
| FIBO and local operators | "Competitor or customer?" | It makes their capacity sellable abroad without giving anyone admin access. | Reviewed kit, and the first certificate with their consent |
| International infra engineers | "Spot-check auditing is known." | Agreement and a citation, plus real cross-vendor measurements and an end-to-end run on real hardware | Repository and evidence, if publication is authorized |
| Lenders and development banks | "Who uses this?" | Utilization risk is their risk, and evidence lowers it. | The cost-of-capital sensitivity |
| Batch and evaluation buyers | "Why not a managed API?" | They will not switch on small jobs. They might for capacity at scale with refund-on-audit-failure terms. | The acceptance contract and detection table |

No single piece is a "wow" on its own. The combination is: a number that reframes a national strategy, a working protocol on real cross-vendor hardware, and the first verified certificate from Mongolian hardware, all arriving while 863 MW of MoUs are trying to become real.

## Sequence and gates

| Phase | Work | Cost and authorization |
| --- | --- | --- |
| 0 | Protocol, economics model, tests and evidence | done, $0 |
| 1 | Replace assumptions with sourced figures: regulator tariffs, B300 system spec, sovereign and project financing yields, operator PUE claims. Write a two-page brief, "Kilowatt-hours vs trusted GPU-hours", in Mongolian and English. | $0, local |
| 1b | Ask the National Dispatching Center or Ministry of Energy for one year of hourly load and capacity, and run the headroom method | $0; **needs outreach authorization** |
| 2 | Cross-hardware agreement study on the 3,080-item workload, two GPU types | under $1; **needs new user authorization** |
| 3 | FIBO or the National Data Center runs the kit, and STEPPE audits from outside: the first Verified Compute Certificate from Mongolia | **needs outreach authorization**; published only with operator consent |
| 4 | Offer the certificate as a due-diligence standard to MoU partners, lenders and buyers | one paid certification or one buyer LOI is the commercial signal |

Kill criteria:
- Honest cross-hardware disagreement is too high for a practical allowance on classification work.
- No Mongolian operator will run the kit within 60 days of authorized outreach.
- Five conversations with lenders, partners or buyers find no one who values a certificate.

If any of these happens, stop or change the hypothesis. Do not add features to manufacture a market.

## Sources (retrieved 30 November 2026 from search summaries; full pages were not reachable from this environment, so verify before external use)

- MoUs, 863 MW, "Sovereign by Design", 4¢ claim, AIIB and Data Law: [Capital Markets Mongolia](https://capitalmarkets.mn/insights/inside-mongolia-s-green-data-centre-push), [Euronews, 25 Aug 2026](https://www.euronews.com/2026/08/25/mongolia-positions-itself-as-asias-next-data-centre-hub), [analysis of the grid share](https://wpnews.pro/news/landlord-of-the-ai-economy-mongolia-bets-half-its-grid)
- Grid, imports and unmet demand: [World Energy Council Mongolia profile](https://www.worldenergy.org/assets/downloads/Asia_Trilemma_MONGOLIA_Profile_Template.pdf), [The Diplomat, Aug 2025](https://thediplomat.com/2025/08/mongolias-continuing-quest-for-energy-security), [The Diplomat, Dec 2024](https://thediplomat.com/2024/12/worlds-coldest-capital-endures-electricity-interruptions-as-mongolia-tackles-energy-insecurity)
- National AI strategy draft (GPU-cluster AI centre): [Fix the AI Gap summary](https://fixtheaigap.com/research/policies/2025-05-01-mongolia-national-ai-strategy-draft/)
- Prior art: TOPLOC, Verde and Judge, as linked above

Reproduce, with no model, GPU, network or key:

```sh
python3 scripts/audit_demo.py
python3 scripts/site_economics.py
python3 -m unittest tests.test_audit tests.test_site_economics -v
```
