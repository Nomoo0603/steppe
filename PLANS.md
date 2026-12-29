# Plans and current state

Last updated 29 December 2026. The history through 21 December is in [docs/history/PLANS-through-2026-12-21.md](docs/history/PLANS-through-2026-12-21.md).

## Where things stand

- **Positioning.** Steppe checks whether AI workloads run on third-party infrastructure produce the same outputs as a trusted reference. Mongolia is the proposed first deployment. Grid-peak scheduling is a secondary, simulated capability.
- **Measured evidence.** One rented NVIDIA RTX 2000 Ada, 30 November 2026. The first run failed silently (FP16 eager attention overflow, 0/100 valid) and was rejected by its pre-registered acceptance check. Eight runs after the FP32-score fix matched the Apple M2 reference on 100/100 requests. Total cost $0.1516. See [docs/fp16-attention-incident.md](docs/fp16-attention-incident.md) and [docs/claims-and-evidence.md](docs/claims-and-evidence.md).
- **Built after the experiment and unit-tested or replayed only:**
  - the commit-then-audit protocol (`steppe/audit.py`);
  - the provider check (`python3 -m steppe check`, which has never been pointed at a live provider);
  - agreement statistics (`python3 -m steppe agreement`);
  - the reproducibility report format (`scripts/reproducibility_report.py`);
  - the operator pilot kit ([docs/pilot/](docs/pilot/));
  - the grid-flex simulation.
- **Catch study, 29 December 2026: measured on a CPU with injected (synthetic) faults, not a GPU benchmark** ([results](docs/catch-study/results.md)). All 56 pre-registered runs finished. Labels caught 18 of 49 faults with no false alarm on 6 harmless differences, and first-token logprobs at 0.1 nats caught 26 of 49, also with none. Long outputs and hidden-state hashes caught more but alarmed on harmless arithmetic changes. FP16 eager attention fails on the CPU exactly as it did on the GPU (`!!!!` for 100 of 100). The pinned model now rebuilds from its 4-bit source on any CPU with every hash matching (`scripts/rebuild_pinned_model.py`).
- **`steppe accept`, built 29 December 2026** ([design note](docs/accept/design.md)). One command tells a buyer whether to keep a GPU they just rented: KEEP, RETURN or CAN'T TELL, with a receipt anyone can re-check and the buyer's own prompts kept on the machine. Labels decide the answers check, as the catch study supports. Recorded on a CPU with the real pinned model: healthy KEEP in 100 s, planted bit flip RETURN in 201 s, the November FP16 setting named rather than blamed on the machine, in 190 s. Not yet run on a GPU. A public reliability record is designed only ([docs/accept/public-record.md](docs/accept/public-record.md)); nothing collects data.
- **Repository map.** [ARCHITECTURE.md](ARCHITECTURE.md) maps the code and [evidence/README.md](evidence/README.md) indexes the evidence folders. Two working notes with private details were removed from the public tree; see [docs/history/README.md](docs/history/README.md).
- **Website.** steppe.works leads with the buyer: test the GPUs you're about to pay for. Test your GPUs is the main action, in the hero and as the nav's button; it leads to the section with the contact address. Run it yourself, the replay commands, is second. The incident report, claims and evidence, pilot guide and sample report are site pages rendered from their docs, so the evidence reads without GitHub; GitHub stays in the footer and Run it yourself, and no popularity counts are shown. Four small interactions explain the product: inspecting any answer in Figure 1, the provider bars moving when the run changes, a calculator for how many answers to re-run, and copyable replay commands. The grid simulation keeps its page at `/grid` but is not linked from the home page or footer; the pilot guide links to it. See [docs/website.md](docs/website.md).
- **Paused on 29 December 2026:** the agreement study across four GPU types and four inference providers on Llama-3.1-8B-Instruct, 3,080 requests with repeats and measured noise floors ([protocol](docs/study/protocol.md), [plan and budget](docs/study/plan.md)). Budgeted at $31.93 with a proposed $50 cap; not authorized. Its documents are kept and marked paused. Its results page renders outside `site/` and reads "Not run" until results exist (`scripts/study_plan.py`).
- **No outside participation yet.** No operator, provider, buyer or research partner has taken part.

## Next, in order

1. **The first real-GPU test of `steppe accept`:** one rented consumer GPU for about 20 minutes, estimated under $1. It runs `accept` once healthy and once with a planted fault, and records the first GPU receipts and timings. Needs the owner's yes.
2. **A census of rented GPUs, planned and not run** ([docs/census/plan.md](docs/census/plan.md)): how often a rented GPU that looks healthy returns wrong answers. Priced with a $50 hard cap; renting needs the owner's yes.
3. One operator-run evaluation on a GPU the operator controls, ideally at a Mongolian data centre. The pilot guide and kit are ready. It needs an operator who agrees to run it.
4. The multi-GPU, multi-provider study in [docs/study/plan.md](docs/study/plan.md), now paused. Before any spend: accept the Llama licence, lock the weight hashes, build and unit-test a study runner outside `worker/`, add a calibration workload, and measure the prompt's token count. Then it needs the owner's approval of the budget.
5. Keep the evidence honest. New results go under new evidence folders and never overwrite the November evidence.

## Standing rules

These are in [AGENTS.md](AGENTS.md): no spending, outreach, deployment or publication without explicit authorization; preserve the NVIDIA evidence and model lock; label simulated and synthetic results.
