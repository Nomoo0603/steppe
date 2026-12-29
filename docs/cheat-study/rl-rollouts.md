# Training data made on GPUs you don't trust: a stronger use than batch labelling?

**A recommendation, not a build. Nothing here has run.** Costs and timings are **hypothetical** estimates. Claims about papers come from their full text, except where a paper is marked as excerpt only.

## The case for it

1. **Untrusted GPUs already do this work.** INTELLECT-2 (arXiv 2505.07291) trained a 32B reasoning model on rollouts from permissionless workers, using a mix of consumer and data-centre cards from more than one vendor. That kind of training needs verification to work at all. A labelling buyer, by contrast, can usually just pay a trusted API.
2. **The damage is worse and harder to see.** A cheap batch label is one wrong answer that someone might notice. A cheap rollout goes into the gradient. Its effect shows up later, as a model that trained worse, with no single bad output to point at.
3. **Long outputs make checks stronger.** Token-DiFR's power grows with the number of tokens checked (arXiv 2511.20621), and a rollout has hundreds or thousands. A one-token labelling answer gives a check almost nothing to work with. This is the main reason Steppe's own long-answer check needs long outputs, and why the cheat study's one-token job is the hardest case for output checks.
4. **The known checks have documented holes.**
   - TOPLOC "is not capable of detecting speculative decoding", where a cheaper model writes the tokens and the large model only prefills (arXiv 2501.16007, §6.2).
   - INTELLECT-2 adds a sampling check for that case. It looks for a bimodal token-probability distribution when a small model generated everything. A small model used only where it is confident would not produce that shape, and that is the gated cheat this study measures.
   - Selection attacks reportedly pass seeded replay checks (arXiv 2612.20458, excerpt only). They save no compute, though; they steer training.

## The case against it, for Steppe now

1. **An incumbent is deployed.** TOPLOC with INTELLECT-2's checks runs in production. Detection primitives alone would add little. What Steppe could add is the honest-difference allowance: which differences between two pieces of hardware are harmless, with both error rates stated. That is the part the deployed checks hand-tune.
2. **Sampled outputs need seeded sampling.** Rollouts are sampled, usually at temperature 1. Token-level verification needs the sampling seed fixed and shared, as DiFR does, or it falls back to weaker likelihood checks. Steppe's runtime is greedy, and `worker/` must stay byte for byte, so a seeded sampler would be new code next to it.
3. **Cross-vendor honest differences are large.** One preprint reports bf16 logprob divergence about 3,000 times higher on one non-NVIDIA vendor (preprints.org 202612.2033, excerpt only). Thresholds would have to be measured for each pair of vendors, and Steppe has no GPU logprob measurement yet: the November GPU reference recorded none.
4. **Honest speculative decoding narrows the gain from cheating.** On a GPU, an honest supplier can already speed up decoding with speculative decoding, which gives exactly the large model's distribution. A token-level cheat gains only the extra speed from skipping verification, which is less than the savings measured here against plain decoding. Whole-rollout substitution, early stopping and quantization save more. The first two are already caught, by the sampling check and the termination check (INTELLECT-2 §2.3.2).

## Recommendation

<!-- rl-recommendation:start -->
**RL rollouts are a stronger use than labelling, but not yet a stronger result. Keep batch jobs for the blind test, and make rollouts the next study once Steppe has measured honest drift on a GPU.**

The evidence for this:

1. **On short jobs, the published cheap-model cheat did not pay** ([results](results.md)). Every substitution that saved 20% or more changed enough answers to be caught, and the confident-only version cost more than honest work. So for a labelling buyer, the measured risks remain the ones Steppe already handles: silent faults like the November FP16 failure, and telling honest drift from real faults. Cheap-model substitution is not one of them.
2. **Rollouts add cheats that short jobs cannot have,** and those cheats do more damage:
   - stopping early;
   - substituting only some tokens;
   - choosing which rollouts to submit.

   Short jobs also cannot show what answer checks miss there: identical answers are invisible to them, and on a long rollout many tokens will be identical even under a cheat.
3. **Steppe's tested parts carry over:**
   - commit-then-audit, with answers fixed before the sample is drawn;
   - an honest-difference allowance with both error rates stated;
   - registered thresholds, kept away from held-out data.

   Its missing parts block both uses alike: no GPU logprob measurement and no seeded sampler. Stage 0 of the [GPU plan](gpu-plan.md) is needed either way.

Order: stage 0 on one GPU first, then the free CPU rollout pilot, then the GPU rollout stage. About 3 days of work and an estimated $0.40 to $3.00 of GPU time beyond stage 0. Nothing is built until the owner chooses this.
<!-- rl-recommendation:end -->

## What it would add, if chosen later

| Piece | Work (estimate) | Compute (estimate) |
| --- | --- | --- |
| Seeded sampler beside `worker/`, with the seed committed before generation | About 1 day | None |
| Token-DiFR on sampled tokens with the shared seed, from the existing `long_answer_check.token_margins` | About 1 day | None |
| Commit to every rollout before the audit sample is drawn; seed-derived prompt choice against cherry-picking, as INTELLECT-2 does | About half a day | None |
| Termination and length checks | A few hours | None |
| CPU pilot: Qwen2.5-1.5B on about 200 GSM8K rollouts of about 300 tokens; honest, gated and substituted | About 1 day | About 2 to 3 CPU hours, free |
| GPU pilot: the same on one 24 GB card, plus one card from another vendor for honest differences | Half a day | About 1 to 2 hours: $0.40 to $3.00 at $0.40 to $1.50 an hour |

The free CPU pilot comes first. Rent nothing before the owner says yes.
