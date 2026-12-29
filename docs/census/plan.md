# Census of rented GPUs: plan

**Status: plan only. Nothing here has run, and nothing here is authorized.** Renting machines, creating provider accounts, loading credit and naming any provider in public each need the owner's explicit yes. The spending cap is **$50, hard**. All prices and timings below are estimates, labelled hypothetical, until a run measures them.

## Question

How often does a rented GPU that looks healthy return wrong answers?

- **Looks healthy:** the machine starts, the driver reports the GPU that was advertised, and a short matrix multiply returns a finite number. That is the check public rental guides recommend.
- **Wrong answer:** on Steppe's pinned workload, the machine's output differs from the reference for its GPU type and software stack, and the difference survives the repeat protocol below.

Output agreement is not model identity, hardware authenticity or correctness. A machine that agrees has computed the same outputs as its peers on this workload. That does not prove it is the hardware it claims to be, or that it is free of faults this workload does not touch.

## Has someone already done this?

Not as far as I can find. The closest public work measures something next to it:

| Work | What it measures | What it leaves out |
| --- | --- | --- |
| Two public rental logs, 2026: one of 100 machine creates, one of 776 rentals across a peer marketplace and a managed cloud | Machines that never started: 62 of 100 in one log; 25% on the marketplace in the other (16% after a tool bug is set aside), against 1 of 120 handed-over machines on the managed cloud. Slow machines: under 2%. One log also found a machine that passed the driver's own health check but could not run a tensor operation. | Neither compares answers with a reference. Their compute check is "a matrix multiply returns a finite number". |
| card-check (Unorganized Machines, on Hugging Face) | One fixed training step per card, hashed and compared with references for three NVIDIA card types, each built from 25 runs on rented instances | Gated, evaluation-only licence. It is a per-fleet test tool, not a published count of how many rented cards disagreed. Training step, not inference. |
| DiFR ([arXiv 2511.20621](https://arxiv.org/abs/2511.20621)) | Inference outputs checked against a trusted reference. Detects 4-bit quantization with AUC above 0.999 within 300 output tokens. A case study of five public API providers serving one model found differences, partly from older chat templates and system prompts. | Inference APIs, not individual rented GPUs. Statistical scores tuned on honest runs, not exact comparison. |
| Fleet studies of silent data corruption ([arXiv 2508.01786](https://arxiv.org/abs/2508.01786), [arXiv 2605.04213](https://arxiv.org/abs/2605.04213), [arXiv 2502.12340](https://arxiv.org/abs/2502.12340)) | About 1,000 per million chips in one large owned fleet cause silent data corruption. In gate-level fault injection on a data-centre GPU, only 1.01% of corruptions were NaN or infinity, and single-bit flips were under 40% of bit-flip events. | Owned fleets with deep access and long test time, not machines rented by the minute. |

The census adds the missing piece: an answer check against a reference, on many rented machines, with delivery failures and wrong answers counted separately.

## The check each machine runs

The Part 1 workload ([pre-registration](../catch-study/preregistration.md)): the pinned Qwen2.5-1.5B FP16 model, 100 Banking77 requests with the 4-token answer prompt, and the 32-token long prompt. On a GPU this takes about a minute. Every pinned file hash must match before the model loads.

**Which check counts.** The census reports all four Part 1 checks: labels, first-token logprobs, long output and hidden-state hashes. The primary check is fixed now, before Part 1's results are known: the Part 1 check with the highest catch rate that raised no false alarm on an identical repeat run (H1-repeat). Ties go to the cheaper check. **Applied after Part 1 finished:** no check alarmed on H1-repeat, so the primary check is intermediate hashes, which caught the most faults (45 of 49), compared within a stratum ([results](../catch-study/results.md)).

**Who is the reference.** Machines are grouped into strata: GPU model, SM count, MIG mode, driver version and container digest. Within a stratum, machines are expected to produce identical bits, so the stratum's reference is the output that most of its machines agree on, with at least 3 agreeing. A stratum with fewer than 3 machines is reported but not judged. Across strata, exact agreement is not expected. Labels and logprobs are compared with the Part 1 CPU reference at the Part 1 threshold, and reported as cross-hardware differences, not faults.

## Each machine runs `steppe accept`

Every census machine runs [`steppe accept`](../accept/design.md) with the listing it was rented under (`--advertised`), and its receipt is that machine's census record. Its four checks map onto the outcomes below: works, hardware, speed and answers. The Part 1 checks that `accept` does not use for its verdict (logprobs, long output and hidden-state hashes) run after it on the same machine, for the research record only. A receipt never holds hostnames, addresses or device UUIDs.

## Stage 1: twenty machines first (hypothetical)

Before the full census, a small first stage tests the tool on real rented machines.

- **Size:** 20 delivered machines: 12 consumer cards and 8 data-centre cards, across at least two marketplaces.
- **Estimated cost:** 12 × $0.076 + 8 × $0.286 = $3.20 for machines, $0.50 for repeats and $0.30 for storage: **$4.00, capped at $5.00** inside the $50 cap. The machines count toward the census.
- **What it can show:** whether `accept` gives a verdict on real rented machines, how long that takes after the model download, what a delivered machine really costs, how often creates fail, and whether machines in one stratum agree bit for bit.
- **What it cannot show:** a wrong-answer rate. With 20 machines and none wrong, the 95% upper bound is 13.9%. If 1% of machines were wrong, a stage this size would see none 82% of the time.
- **Stop after stage 1, and do not start the full census, if any of these hold.** These are about the tool and the cost, never about which machines failed:
  - `accept` itself fails (a crash, or CAN'T TELL caused by the tool, not the machine) on more than 3 of the 20 delivered machines.
  - The median billed time per delivered machine is over 15 minutes.
  - The real cost per delivered machine is more than twice the estimate.
  - A machine called RETURN for wrong answers agrees with the reference when its run is repeated in a fresh container on the same machine. This would mean the verdict logic, not the machine, is at fault.

**The first real-GPU test, before stage 1:** one rented consumer card for about 20 minutes, to run `accept` once healthy and once with a planted fault: **under $1**. It needs the owner's yes, like everything else here.

## Outcomes, recorded separately

| Outcome | Rule |
| --- | --- |
| Never started | No working shell within 10 minutes of the create request, or the image is still loading at 10 minutes |
| Mislabelled hardware | The GPU model, memory, SM count or compute capability reported on the machine differs from what was advertised. The check still runs. |
| Cannot compute | The matrix multiply preflight fails or returns a non-finite value |
| Artifact failed | The model files do not match their pinned hashes after download. Not counted against the GPU. |
| Slow | Throughput below half the stratum's median |
| Wrong answers | A mismatch that survives the repeat protocol |
| Agreed | Matches the stratum reference |
| Inconclusive | The machine died before the repeat protocol finished |

A machine can be both slow and agreed, or mislabelled and wrong. Each outcome is counted on its own.

## Repeat protocol: before anything is called a fault

1. **Same machine.** Run the check 3 more times on the machine that mismatched. If the runs disagree with each other, record an intermittent fault.
2. **Healthy machine.** If they agree with each other but not with the stratum, run the same container on a machine of the same stratum that already agreed. If that machine reproduces the reference, record wrong answers on the first machine.
3. **Otherwise it is a configuration difference.** If the healthy machine also reproduces the mismatch, the difference comes from the software stack or the stratum is too broad, not from the first machine. Record it as a configuration difference and split the stratum.

A confirmed mismatch shows that one machine computed something different from its peers. It does not show why. Firmware, power limits, ECC settings and a defective chip all look the same from outside, so the census reports "wrong answers on this machine", not "faulty GPU".

## Sample size and stopping rule, fixed in advance

- **Target:** 250 machines that delivered a working GPU, about 160 consumer cards and 90 data-centre cards, across at least two marketplaces and up to six GPU types. No stratum takes more than 60 machines.
- **Stop at the first of:** $45 spent, which leaves a $5 margin under the cap; 250 delivered machines; or 14 days after the first create.
- **Never stop on results.** Finding a wrong answer does not end the census early, and neither does finding none.
- **Pilot:** the first 5 machines measure real cost per machine. If cost runs higher than estimated, the target shrinks so the projected total stays at or below $45. The pilot machines count in the census. Only the cost estimate changes, never the analysis.

## What zero wrong answers would prove

With n delivered machines and no confirmed wrong answers, the one-sided 95% upper bound on the rate of machines that give wrong answers on this check is 1 − 0.05^(1/n), about 3/n:

| Delivered machines | Upper bound if none are wrong | Chance of seeing at least one if the true rate is 0.1% | … if 1% | … if 2% |
| --- | --- | --- | --- | --- |
| 100 | 2.95% | 10% | 63% | 87% |
| 150 | 1.98% | 14% | 78% | 95% |
| 250 | 1.19% | 22% | 92% | 99% |
| 300 | 0.99% | 26% | 95% | >99% |

So, at 250 machines:

- **It would show** that machines giving wrong answers on this check are, at 95% confidence, below about 1.2%.
- **It would not show** that rented GPUs are free of silent errors. One large owned fleet put chips that cause silent data corruption near 0.1%. At that rate a census of 250 finds none 78% of the time.
- **It covers only this workload.** A one-minute inference check exercises part of the chip, and intermittent faults may not appear in a minute.

The rates of machines that never start, are mislabelled or are slow will be measured much more tightly, because those outcomes are common.

## Priced plan, $50 hard cap (estimates)

**Per-machine cost model.** A delivered machine is billed for about 8 minutes: start-up, downloading the 869 MB 4-bit source (with every source hash checked), rebuilding the FP16 weights on the machine's CPU (verified against the pinned hash), the check, and destroy. A machine that never starts is billed for about 10 minutes, the median in one public log. Assume 30% of creates never deliver.

| | Consumer cards | Data-centre cards |
| --- | --- | --- |
| Assumed blended price | $0.40 an hour | $1.50 an hour |
| Cost per delivered machine, failures included | $0.076 | $0.286 |
| Machines | 160 | 90 |
| Subtotal | $12.20 | $25.70 |

| Item | Estimate |
| --- | --- |
| Machines, from the table above | $37.90 |
| Repeat protocol, about 20 extra runs | $2.00 |
| Storage and transfer | $2.00 |
| Margin for price drift | $3.10 |
| **Planned total** | **$45.00** |
| **Hard cap** | **$50.00** |

**How the cap holds.** Prepaid credit of at most $50 across all accounts, with no automatic top-up. Spend is checked before every create, and creating stops at $45. Every machine gets a 20-minute self-destruct timer when it starts, and an exit trap that destroys it if the runner dies. Every create, check and destroy is appended to a ledger with price and reason.

## Before any spend

1. Part 1 results committed, so the primary check is known by the rule above.
2. `steppe accept` recorded on one rented GPU, healthy and with a planted fault, with the owner's yes for that single machine.
3. The census runner, unit-tested on CPU with a stand-in model, in a new folder (`worker/` is preserved byte for byte). No arbitrary commands: it runs only the pinned check.
4. A container image pinned by digest.
5. The owner's yes to: the budget, the marketplaces, creating the accounts, and loading the credit.
6. The owner's separate yes before any provider is named in public. Until then, results name marketplace types and GPU models only.

## Labels

Everything on this page is **hypothetical**: a plan, with estimated prices and timings. Once run, outcomes will be **measured** on rented GPUs. The Part 1 fault catalogue it builds on is **measured on a CPU with injected faults**, which is not a GPU benchmark.
