# Taking the cheat study to GPUs and larger models, within $25

**Status: plan only. Nothing here has run, and nothing here is authorized.** Renting any machine, creating accounts, loading credit and naming a provider in public each need the owner's explicit yes. Prices and times are **hypothetical** estimates, using the census plan's assumption of $0.40 to $1.50 an hour for one card. The $25 is a planning figure, not approval to spend.

## Why GPUs are the next step

The CPU pilot leaves three gaps that only real GPUs close:

1. **The honest-difference thresholds come from CPU variants alone.** The November GPU reference recorded labels only, no logprobs, so how far honest GPU runs drift in logprobs and Token-DiFR is unmeasured. If honest GPU drift is wider than the CPU thresholds allow, those thresholds would raise false alarms on honest suppliers. Wider thresholds would then let more cheating through.
2. **Savings are FLOP estimates and CPU seconds.** A GPU's speed-up from a smaller model on short prompts can be well below the FLOP ratio, because small batches are limited by memory and launch overhead. "Meaningful saving" has to be measured where suppliers actually run.
3. **One model pair, one size.** A 1.5B model with a 0.5B substitute is small. The gap between the cheaper model's answers and the honest ones, and so what can be detected, may change with size.

## Stages, in order, each stopping for the owner's yes

| Stage | What runs | Cards and time (estimate) | Cost (estimate) |
| --- | --- | --- | --- |
| 0. Single-GPU test, already planned | `accept` healthy and with a planted fault on one 24 GB consumer card. **Added:** the cheat study's R, S and the three honest variants on that card, saving option logits. This measures GPU-against-CPU honest drift and real GPU savings for 1.5B against 0.5B. | 1 card, about 30 minutes | $0.20 to $0.75 |
| 1. Honest drift across hardware | The honest runs (R and the variants) on two more card types, one from a second vendor if available. This gives thresholds from more than one machine. | 2 cards, about 30 minutes each | $0.40 to $1.50 |
| 2. Larger honest model | Same registered design with Qwen2.5-7B-Instruct as the honest model and the 1.5B and 0.5B as substitutes. FP16 fits on one 24 GB card. The revision and every file hash are pinned in a new registration before renting, as for the 1.5B model. | 1 card, about 1.5 hours including download | $0.60 to $2.25 |
| 3. Long outputs | Seeded sampled answers of about 300 tokens, for the long-answer and rollout questions in [rl-rollouts.md](rl-rollouts.md). This runs only after the free CPU pilot there. | 1 to 2 cards, about 1.5 hours | $0.60 to $2.25 |
| Repeats, failed starts, storage | One replacement card hour, and disk | | $0.90 to $3.50 |
| **Total** | | about 5.5 card hours | **$2.70 to $10.25** |

That leaves at least $14.75 under the $25 figure, for price drift or a second larger-model pair (for example 14B on a 48 GB card, about $1.50 to $4.00 more).

## How the cap holds

The rules are the same as in the blind-test plan:

- prepaid credit of at most $25, with no automatic top-up;
- spend checked before every create, and creating stops at $22;
- a self-destruct timer on every machine, plus an exit trap;
- a ledger of every create, check and destroy, with price and reason.

New observations go in new evidence folders. The November evidence and `worker/` are not touched.

## What each stage decides

- **Stage 0.** Do the CPU thresholds hold on a GPU? If honest GPU drift is larger, the registered thresholds are re-derived from GPU calibration data in a new registration, and the CPU result keeps its own label. This stage also gives the first measured GPU saving.
- **Stage 1.** Is one threshold enough across vendors, or does each pair of vendors need its own allowance?
- **Stage 2.** Does the CPU pilot's answer hold for a 7B model?
- **Stage 3.** Do long outputs make the gated cheat catchable from the answers alone, as Token-DiFR's power argument predicts?
