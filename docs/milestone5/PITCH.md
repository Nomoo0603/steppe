# How to show STEPPE

30 November 2026. Talk track and unsent drafts for the founder to use personally. Nothing here was sent, and preparing it authorizes no spending, outreach or publication by an agent.

The page to show is `reports/STEPPE-Proof-of-Delivery.html`. It opens offline in any browser, and a private hosted copy exists for sharing. Rebuild it with `python3 scripts/build_proof_page.py` after any evidence changes. Open it, press **Run audit** a few times, then switch to the broken FP16 run. The page does the convincing; you narrate.

## The 60-second version

> Mongolia signed MoUs for 863 megawatts of data centres. Last winter our grid ran at full capacity with no reserve, this winter's peak is projected at 1,956 MW against 1,836 MW installed, and imports fill the gap, so 863 MW of ordinary data centres would mean more blackouts in Ulaanbaatar in January. The pitch is cheap power, but power is not what Mongolia lacks most. It lacks power at 7 p.m. in winter.
>
> So build compute that steps aside. Batch AI work, such as evaluations, classification and data processing, can pause at a checkpoint for the evening peak and catch up overnight. I simulated a year: a fleet sold at 70% of capacity can shut down every winter evening, 600 hours a year, and still deliver every 24-hour job on time.
>
> Buyers will only accept paused, faraway compute if they can check it. So the same system audits every batch: the provider commits to every answer before it knows which will be checked. This page runs that audit live on our real NVIDIA results. Our own first GPU run had a silent fault, and the audit rejects it.
>
> Next: one GPU at a Mongolian site, and one year of hourly grid data, to say exactly how many megawatts of this Mongolia can host.

## Who to show it to, in order

| Order | Who | What you ask for | Why this order |
| --- | --- | --- | --- |
| 1 | One trusted infra engineer or professor | 20 minutes of hard critique | Find the weak spot before a decision-maker does |
| 2 | A technical owner at FIBO Cloud or the National Data Center | One compatible GPU slot for about 45 minutes, run by their engineer | Certificate 001 turns the page from preparation into evidence |
| 3 | National Dispatching Center or Ministry of Energy | One year of hourly load and capacity data | Turns "compute that steps aside" into a megawatt number for Mongolia |
| 4 | The MoU programme team, digital ministry or a lender advisor | A conversation about "certify before you finance" and flexible interconnection | Strongest after Certificate 001 exists |
| 5 | Batch and evaluation buyers | A paid pilot with refund-on-audit-failure | Needs certified Mongolian supply to sell |

## Objections, with honest answers

| They say | You say |
| --- | --- |
| "Spot-check auditing already exists: TOPLOC, Gensyn." | "Yes, and I cite them. They target decentralized networks and model internals. I am answering a commercial question for a region: can a buyer sign for work from a new datacenter? It works with any runtime and comes with the economics and receipts." |
| "This is a 1.5B model on 100 items." | "It is a qualification workload, deliberately small and frozen. The 3,080-item, 77-intent set is prepared. Scale changes the cost of checking, not the method, and the page shows the checking cost at one million items." |
| "Your economics are assumptions." | "Every input is labelled, and the conclusion holds across 36 scenarios. Give me your real capex, power and financing numbers and I will rerun it in front of you." |
| "Cheap power is still an advantage." | "It is, and the model counts it. It is just smaller than the utilization and financing gaps a new site faces. The lever Mongolia can actually move is trust." |
| "Why would an operator help you?" | "It costs them one GPU for 45 minutes, with no admin access or inbound ports. In return they get the first independent evidence that their capacity delivers to international standards." |
| "Mongolia doesn't have the electricity." | "Correct for always-on data centres: the winter peak is projected to exceed installed capacity. Batch compute that pauses for the peak adds nothing to it. At 70% utilization a fleet can shut down every winter evening and keep 24-hour deadlines." |
| "Pausing GPUs wastes expensive hardware." | "Only if the fleet is full. Below about 75% utilization the work shifts to other hours, and checkpoint reloads cost 0.05% of it. Above that, winter is the limit, so sell less in winter." |
| "Who pays?" | "Not proven yet. The hypotheses are lenders and MoU partners paying for site certification, and buyers paying for audited delivery. The kill criteria are in STRATEGY.md." |

## Drafts to adapt (unsent)

**To a Mongolian operator's technical owner**

> Hello [name], I'm a Mongolian computational science student building STEPPE, an independent way for international buyers to verify AI work delivered by a datacenter. I have recreated a pinned model exactly on NVIDIA hardware, built an audit that rejected our own faulty GPU run, and reconciled the cost to the cent. I would like to issue the first Verified Compute Certificate from a Mongolian GPU. It needs one compatible NVIDIA GPU for about 45 minutes, run by your engineer from a reviewed kit, with no administrator access, inbound ports or customer data. You see the full result first, including anything unfavourable, and nothing is published without your consent. Could I show you the 5-minute demo?

**To an MoU partner, lender or ministry advisor**

> Hello [name], Mongolia's 863 MW of data-centre MoUs will need evidence that the capacity delivers work international buyers accept. My analysis suggests cheap power is worth only a few points of GPU utilization. Utilization and financing cost, both trust variables, decide competitiveness. I have built a working audit protocol on real NVIDIA hardware and would value 20 minutes to show it and hear what evidence your financing or partnership decisions require.

Translate into Mongolian yourself for Mongolian recipients, and check names, titles and the official channel before sending.
