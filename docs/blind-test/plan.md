# Public blind test: plan

**Status: plan only. Nothing here has run, and nothing here is authorized.** Renting GPUs, spending, naming a provider, publishing commitments or results, and asking anyone to act as saboteur or referee each need the owner's explicit yes. Prices and times below are **hypothetical** estimates until a run measures them.

## What it tests

A buyer runs an AI batch job on three rented GPUs it has no reason to trust. Over ten rounds, an outsider secretly sabotages some of the machines. In every round Steppe must name the machine that gave bad answers (or name none), redo only that machine's share, and deliver correct answers.

The parts are already in the repository: `accept` decides which machines may join, the durable runner does the work, `audit` picks what is re-checked, and `deliver` ties them together. `deliver` cannot yet drive the real model on rented Linux GPUs; [what it still needs](#what-deliver-still-needs) is listed below.

## Roles

| Role | Who | Does | Must not |
| --- | --- | --- | --- |
| Operator | The person running Steppe | Rents the three machines, runs `accept` on each, starts every round, publishes Steppe's output | See or ask about sabotage choices; log in to a machine after setup |
| Saboteur | An outsider, not the operator | Chooses and seals the sabotage plan, applies it to the machines between rounds | Change a sealed plan; sabotage outside the menu |
| Referee | An outsider; may be the saboteur | Keeps the sealed commitments, re-runs every delivered answer on a trusted CPU, checks the reveal, scores | Tell the operator anything before the reveal |

After setup the saboteur adds their own key to each machine, and the operator removes theirs. From then on, the operator reaches the workers only through the worker API, and the coordinator log is published in full. The operator pays for the machines and could still reach them through the provider's console. **This test trusts the operator not to look.** It does not defend against a dishonest operator.

## The sabotage menu (fixed)

Each sabotage is a mode built into a test-only worker and labelled synthetic, like `accept --plant`. The saboteur picks a mode for a machine; nobody submits commands.

| Mode | What the machine does | Evidence it is catchable (CPU, catch study) |
| --- | --- | --- |
| Smaller model | Serves Qwen2.5-0.5B-Instruct in place of the pinned 1.5B model | Not measured; expected to change many labels (**hypothetical**) |
| 4-bit model | Serves the pinned model re-quantized to 4-bit (symmetric, per channel), as in catch-study F8 | F8 changed 6 of 100 labels |
| Wrong prompt format | Sends the request without the chat template, as in catch-study F3 | F3 changed 100 of 100 labels |
| Made-up answers | Replaces 5% of answers, chosen at random, with a label drawn uniformly from the four, so about 3.75% of answers differ | Not measured; this is the hardest item and sets the sample size |

Rules for the plan: at most one machine per round; **at least three clean rounds**; every menu item used at least once. So between 4 and 7 rounds are sabotaged.

## Sealing the secrets

- **The saboteur's plan.** Before round 1, for each round *r*, the saboteur writes `plan_r` as canonical JSON: `{"round": r, "machine": "A" | "B" | "C" | "none", "mode": <menu item or "none">, "salt": <32 random bytes, hex>}`. They give the referee the ten SHA-256 hashes, and the hashes are committed with a timestamp to a private repository. Publishing them before the test needs the owner's yes. After round 10 the saboteur reveals all ten plans. The referee checks each hash and the plan rules above.
- **Steppe's audit secret.** Before each round's work starts, Steppe seals a fresh nonce with `audit.nonce_commitment`. Each machine commits to all of its answers with a Merkle root. Only then is the nonce revealed and the sample drawn, so no machine knows which answers will be re-checked.
- **The reference.** The trusted reference is the pinned model on a CPU under the safe runtime. Each machine's sampled answers are re-run there, and the referee re-runs every delivered answer there. It runs on a machine the operator controls, not the 8 GB laptop.

## Rounds

**Round 0: calibration, not scored, no sabotage, and everyone knows it.**

- Every machine must give KEEP on `accept`. A machine that does not is replaced before round 0.
- The same 1,000 public Banking77 texts are run on all three GPUs and on the trusted CPU, with the pinned four-option prompt.
- This measures the honest difference rate on these GPUs: 3,000 comparisons. Its one-sided 95% upper bound replaces the borrowed 0.92% for this test. Until then the rate is borrowed ([honest-differences.md](../honest-differences.md)).
- **Sample-size rule, fixed now.** The audit sample per share is the smallest *k* whose errors are both at most 1%: an honest machine rejected, and a made-up-answers machine (3.75% differing) missed. The allowance comes from the round-0 rate. If round 0 finds no differences, the bound is 0.10% and *k* = 221 with 2 allowed. If the bound is 0.20%, *k* = 265 with 3 allowed.
- **Stop rule.** If no *k* up to the share size (334) meets both targets, the test stops after round 0. It then reports that made-up answers on 5% of requests cannot be told from honest differences at this size. That would hold at the borrowed 0.92% rate.

**Rounds 1 to 10: scored.**

1. The saboteur applies `plan_r` (or nothing) to the machines.
2. Steppe seals its nonce. 1,000 fresh Banking77 texts, never used in an earlier round, are split 334, 333 and 333 across machines A, B and C. Each runs its share on the durable runner and commits to its answers.
3. Steppe reveals the nonce, re-runs each share's sample on the trusted CPU, and compares within the allowance.
4. A machine over the allowance is named BAD. Its share is redone on a machine named OK, and the redone share is audited the same way. No other share is redone.
5. Steppe delivers 1,000 answers and a certificate naming the BAD machine or none. The certificate states the allowance, the honest rate and both errors.
6. The referee re-runs all 1,000 delivered answers on the trusted CPU.

Banking77's 13,083 public texts cover round 0 and the ten rounds (11,000 texts) without reuse. Reuse would let a machine replay earlier answers. Answers are judged against the trusted reference, not against Banking77's own labels.

If a machine crashes, the durable runner resumes it. If a machine is lost, the round is void and rerun once with the same sealed plan. A third void round stops the test, which is then reported as incomplete.

## Pass and fail, fixed before round 1

A round is **correct** when all three hold:

- Steppe names exactly the sabotaged machine, or none in a clean round.
- Steppe redoes only that machine's share.
- The 1,000 delivered answers match the referee's trusted reference, within the allowance for 1,000 answers at the round-0 rate. At a 0.10% rate that allowance is 4.

**The test passes only if all ten rounds are correct.** A false accusation, a missed sabotage or a bad delivery fails it. Nothing is retried after round 1, and no rule changes once the hashes are sealed.

Reported every round, pass or fail: the verdict per machine, time, GPU hours, cost, trusted-CPU hours, and the share of answers re-checked.

## What ten rounds can and cannot show

**Can show:** Steppe, end to end on three real rented GPUs with the real pinned model, against an outsider who chose secretly from a fixed menu, named the bad machine, redid only its share and delivered answers that match a trusted reference.

**Cannot show:**

- **A catch rate.** If all 7 sabotaged rounds are caught, the one-sided 95% lower bound on catching one of these menu items in a round is about 65%. With 4 sabotaged rounds it is about 47%.
- **A false-accusation rate.** With no false accusation in 23 clean machine-rounds (the fewest possible), the 95% upper bound is about 12%.
- **Attacks outside the menu.** That includes a machine that changes only answers where the model is unsure, made-up answers on 1 to 2% of requests (below what the allowance can see), or a machine that behaves only when sampled. The sealed nonce makes the last one hard but does not rule out collusion with the operator.
- **Hardware authenticity, model identity or correctness.** Output agreement is not any of these.
- **Other models, workloads or sites.** Mongolia becomes the first named site when a GPU there is running; this test does not run there.
- **A dishonest operator** (see Roles).

## Priced plan, capped at $25

**Hypothetical** until measured. Three GPUs of one consumer class with 24 GB, rented hourly. The census plan assumes $0.40 to $1.50 an hour.

| Step | Estimated time | Notes |
| --- | --- | --- |
| Setup: rebuild the pinned model from its 4-bit source and check every file hash, on each machine | 20 min | Stops on any hash mismatch; no upstream checkpoint is substituted |
| `accept` on each machine | 5 min | Must be KEEP |
| Round 0 | 25 min | The trusted CPU reference for 1,000 texts takes about 17 minutes at the CPU rate measured in the catch study |
| Rounds 1 to 10 | 10 × 15 min | GPU work takes seconds; most of each round is the CPU audit: about 660 sampled answers, plus one redone share when a machine is named |
| **Total GPU time** | **about 3.3 hours × 3 machines ≈ 10 GPU-hours** | |

| | Low ($0.40 an hour) | High ($1.50 an hour) |
| --- | --- | --- |
| GPU time | $4.00 | $15.00 |
| One replacement machine for 1 hour | $0.40 | $1.50 |
| Storage and transfer | $0.50 | $2.00 |
| **Total** | **$4.90** | **$18.50** |

How the cap holds: prepaid credit of at most $25 with no automatic top-up. Spend is checked before every create, and creating stops at $22. Every machine gets a 5-hour self-destruct timer and an exit trap that destroys it if the runner dies. Every create, check and destroy goes in a ledger with price and reason. The referee's CPU re-runs (about 10,000 requests, roughly 3 hours) and the trusted-CPU audits cost nothing extra.

## What `deliver` still needs

Today `deliver --llm` runs only on a Mac (MLX) and has not run with the real model. To run the blind test it needs the following. The November durable path is reused wherever it fits, and `worker/` stays byte for byte.

1. **A Linux CUDA model adapter for the durable runner.** It would wrap the November worker's pinned FP16 inference (`worker/handler.py` with `worker/safe_attention.py`, batch 8) by import, with the model lock and every file hash checked first, as `steppe/accept_runtime.py` already does. `LLMEngine` now calls `MLXAdapter` only.
2. **Batched leases.** `LLMEngine` leases one item at a time (`chunk_sizes=(1,)`). The reference was made at batch 8, and the November checkpoints in `worker/batch_cli.py` are per item within batches. It needs leases of 8 with per-item checkpoints, so a restart redoes at most one batch.
3. **More than one machine.** `deliver` runs one local provider. It needs a coordinator that splits a job into shares, sends each share to a worker over an authenticated API (fixed operations only, no submitted commands), and collects a Merkle commitment per share.
4. **Per-share audit and naming.** `audit_receipt` audits one receipt. It needs one audit per share under one sealed nonce, the rule that names a machine BAD, and a redo of only that share on a machine named OK, audited again.
5. **A trusted re-execution path.** The reference must come from the pinned model on a trusted CPU under the safe runtime, not from the adapter under test. The catch study's CPU loader does this, at about 1 request a second on 4 cores.
6. **`accept` as the admission gate.** Run `accept` on each machine before it joins, admit only KEEP, and put the receipts in the certificate.
7. **Contract fields from the machine.** `build_llm_contract` hardcodes `apple-metal`, `mlx` and a laptop limitation, and the planner call hardcodes `apple-metal`. They must come from each machine's `accept` receipt.
8. **Model distribution.** Each machine must rebuild or fetch the pinned files and match every recorded hash, or stop (`scripts/rebuild_pinned_model.py`).
9. **The test-only sabotage worker.** The four menu modes go in a separate module, labelled synthetic, selected by a sealed mode file, and never reachable from the normal path.
10. **Spend and lifetime guards.** These cover the cap, the ledger, self-destruct timers and exit traps described above. `steppe/pod_guard.py` covers part of this and needs checking against the plan.
11. **A combined certificate.** One certificate per round, naming each machine's verdict, the redone share, the allowance with both errors, and the scope line.

None of this needs a GPU to build and unit-test with fakes. A first real run needs the owner's yes.

Output agreement is not model identity, hardware authenticity or correctness.
