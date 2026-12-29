# Allowing for honest differences

Two honest machines running the same model do not always give the same answer. A restart, a different serving engine, a different batch size or a different kernel can flip a decision. A check that allows no differing answers rejects some honest suppliers.

`steppe accept`, `steppe check` and the language-model path of `steppe deliver` now allow a few differing answers. The number allowed is chosen from a stated honest rate, and every report gives both of its errors: how often an honest supplier is rejected, and how often a bad one is missed.

## The rate is borrowed

The honest rate is **borrowed, not measured by Steppe**. It comes from *The Noise Floor of a Quantization Comparison* (Blagojevich and Sunderland, November 2026, arXiv 2611.15671). The authors measured changed decisions on 2,400 public decisions, with two other decision models (9B and 27B parameters) on one GPU:

| Source of difference | Decisions changed |
| --- | --- |
| Restarts, engine, batch size and kernel changes (honest) | 0 to 0.92% |
| 8-bit quantization | 0.88 to 2.12% |
| 4-bit quantization | 3.50 to 5.79% |

Steppe uses the top of the honest range, 0.92%, as its honest rate. These numbers are on file in [data/honest-differences.json](../data/honest-differences.json).

The rate is labelled borrowed until it is measured on Steppe's own GPUs with the pinned model. What Steppe has measured so far points lower. Under the safe runtime the pinned model gave 100 of 100 matching labels on an M2, on an NVIDIA RTX 2000 Ada and on a CPU, and in all 6 harmless CPU changes of the catch study. That is too few comparisons to replace the borrowed rate.

## The rule

The allowance is the smallest number of differing answers that rejects a supplier at the honest rate no more than 1% of the time. The count of differing answers is treated as binomial. `steppe/audit.py` has `choose_allowance`, `miss_probability` and `allowance_terms`.

## What it gives

Arithmetic, at a borrowed honest rate of 0.92% and a 1% target:

| Answers compared | Allowed to differ | Honest supplier rejected | 8-bit at 2.12% missed | 4-bit at 3.50% missed | 4-bit at 5.79% missed |
| --- | --- | --- | --- | --- | --- |
| 20 (default audit sample) | 2 | 0.08% | 99.2% | 96.9% | 89.4% |
| 100 (`steppe accept`) | 4 | 0.24% | 93.8% | 72.7% | 30.6% |
| 919 | 16 | 0.61% | 25.4% | 0.11% | 0.00% |

**The stated 919 example checks out.** 919 samples with 16 allowed rejects a 0.92% honest supplier 0.61% of the time and misses a 3.5% bad one 0.11% of the time. Sampling 919 from a batch of 1,000,000 without replacement gives the same figures to two decimal places: 0.60% and 0.11%.

**Two limits follow from this table.**

- **100 answers cannot tell honest noise from a 4-bit model by counting differing labels.** At 100 requests, `accept` misses a 3.5% supplier 73% of the time. Its answers check is for gross faults: the FP16 incident, a corrupted weight, a missing chat template or attention mask. Both errors fall to 1% or less only from about 647 compared answers (12 allowed) for a 3.5% bad rate, and about 2,191 (31 allowed) for 2.12%.
- **The audit can no longer see error rates below the honest rate.** The old example, "re-running 919 of a million catches 0.5% wrong answers 99% of the time", assumes honest runs agree exactly. With 16 differences allowed, the same sample catches a 0.5% error rate almost never. The examples now carry that assumption in words.

## What changed in the catch study

Exploratory, on the saved catch-study runs (CPU, injected faults): with 4 of 100 allowed, the label check catches 16 of 49 faults instead of 18. It no longer catches F4, a changed system prompt that changed 2 labels, or B3 seed 5, an activation flip that changed 1. None of the 6 harmless changes altered any label.

## Where it applies

- **`steppe accept`:** 4 of 100 may differ. The receipt records the allowance, the honest rate and its source, and both errors. `accept-verify` recomputes the allowance from the stated rate and fails if it does not match. `--honest-rate` changes the rate, and the receipt then says that whoever ran it chose the rate.
- **`steppe check`:** the CLI chooses the allowance for the audit sample from the borrowed rate unless `--exact` is given. The report gives both errors either way.
- **`steppe deliver --llm`:** the contract allows 2 of the 20 sampled answers to differ, and records why. The stdlib classifier path still allows none, because it is re-executed by the same deterministic code.

Output agreement is not model identity, hardware authenticity or correctness.
