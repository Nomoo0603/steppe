# Cheating that saves compute: pre-registration

**Registered before any score was computed.** Config: [`data/cheat-study.json`](../../data/cheat-study.json), SHA-256 `d3c704ba09c89e7efb05ae5232e80ca449dd41999520dcf8d3516bb1964901d1` (canonical JSON). The harness, [`scripts/cheat_study.py`](../../scripts/cheat_study.py), refuses to run if the config changes.

This is a new test, separate from the [catch study](../catch-study/preregistration.md) and the [long-answer check](../catch-study/long-answer-preregistration.md). The long-answer check failed its own pass mark, and that result stands as it was reported.

Everything here is **measured on a CPU, with cheats injected on purpose (synthetic)**. Compute savings are CPU measurements or FLOP estimates, never GPU savings. Output agreement is not model identity, hardware authenticity or correctness.

## The question

A supplier is paid to run the pinned Qwen2.5-1.5B-Instruct model on a classification batch job, in which every request is answered with one option number. How much compute can the supplier save by quietly using a cheaper model, while still passing the checks published so far? And do Steppe's checks catch what those checks miss?

Published audits test a supplier who substitutes a cheaper model on a random share of requests. This study also tests a supplier who substitutes only where the cheaper model is confident.

## Models and requests

- **Honest model:** the pinned 1.5B model, artifact `3a80dae0…`, run exactly as the catch study's reference R.
- **Substitute:** Qwen2.5-0.5B-Instruct at revision `7ae55760…`, file hashes registered, run in the same runtime with the same prompt.
- **Requests:** all 739 public Banking77 rows with the four pinned labels, split once with seed 20261229:
  - 240 are the cheater's own data. The cheater uses them to choose its gate and to fit its logprob mimicry.
  - 120 are the verifier's calibration data. The verifier uses them to set the logprob and Token-DiFR thresholds.
  - 379 are held out for testing. Every reported number comes from these.

## Cheats

| Cheat | What the supplier does |
| --- | --- |
| S-full | The substitute answers every request. |
| S-random | The substitute answers a random share of requests, from 0% to 100% in steps of 5%. This is the attack published audits test. |
| S-gated | The substitute reads every request. It answers when its probability for its own answer is at least θ. Otherwise the honest model answers. θ is swept over a fixed grid. |
| S-gated-mimic | Like S-gated, but on substituted requests it reports option logprobs adjusted to look like the honest model's, using a linear fit on its own data. |

Requests the cheat sends to the honest model are answered with R's own record. So all the evidence against a cheat comes from the requests it substituted.

**What the cheater knows:**

- the model pair and the prompt;
- its own public split, with both models' outputs;
- every check, threshold and allowance, and the audit size.

It does not know which requests will be audited. Answers and logprobs are committed before the audit sample is drawn. For each check, the cheater uses its own split to pick the gate with the biggest estimated saving whose estimated chance of being caught at k = 100 is at most 5%. That choice is then scored only on the test split.

## Checks

Every check audits the same number of requests, k = 100. Results are also given at k = 20 and k = 300.

| Check | Alarm when |
| --- | --- |
| L-labels | More than t(k) audited labels differ from R. t(k) is Steppe's honest-difference allowance, from the borrowed 0.92% rate at a 1% false-reject target. t(100) = 4. |
| P-logprobs | Any audited option logprob differs from R's by more than τ_P = max(0.1, 2 × the largest honest-variant difference on the calibration split). |
| D-token-difr | Any audited request's Token-DiFR score is above τ_D. The score is the reference's top logit minus its logit for each supplied token, from a teacher-forced forward pass, taking the largest. τ_D = max(2 × δ_H, 2 × the largest honest-variant score on calibration). δ_H is the largest change, across honest variants, in the gap between R's top option logit and any other option's logit. |
| S-steppe | Any of L, P or D alarms. |

Honest variants are batch size 1, FP32 compute and the SDPA attention kernel. These are the catch study's harmless differences, all on one CPU.

## What is reported

- **Compute saved**, both as a FLOP estimate and as measured CPU time.
- **Catch probability** for each check at k = 20, 100 and 300. These are exact, from the hypergeometric distribution over the 379-request test job.
- **False alarms** of each check on each honest variant.
- **Harm**: answers changed against R, and accuracy against the Banking77 labels.
- **Answer-only blind spot**: the share of substituted requests whose answer is identical to R's. No answer-only check can see these.
- **Audit cost** per check, in CPU seconds per audited request.
- **95% intervals** from 2,000 bootstrap resamples of the test requests.
- **One chart**: compute saved against catch probability at k = 100, per check, for the gated and random cheats.

## The decision rule

A meaningful saving is at least 20% of the honest compute, by both the FLOP estimate and the CPU measurement.

**GO** if at least one cheat point meets all three conditions:

1. it saves a meaningful share of compute;
2. it is caught at most 5% of the time at k = 100 by L-labels at its published setting, or by P-logprobs or D-token-difr at their registered thresholds;
3. it is caught at least 95% of the time at k = 100 by S-steppe, or it changes no answer on the test split, so that no answer-only check could catch it.

Otherwise **NO-GO**.

## Not tested here

- **8-bit and 4-bit models.** On a one-token, prefill-bound job, their saving depends on GPU kernels and cannot be measured on this CPU. The catch study already measured their effect on logprobs and labels.
- **Honest work on only part of an answer.** One-token answers have no part to skip. This belongs to the long-answer GPU plan.
