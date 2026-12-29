# A rented GPU returned 100 wrong answers and no error

Incident report, NVIDIA reference run, 30 November 2026. Every number below is recomputed from files in this repository. The [claims table](claims-and-evidence.md) lists the evidence for each one.

## Summary

I ran a small open model on 100 public classification requests on one rented NVIDIA RTX 2000 Ada. The first run returned `!!!!` for every request and raised no exception. The cause was FP16 overflow in attention scores: Transformers' eager attention multiplies Q and Kᵀ in FP16 before scaling, and for this model the unscaled products exceed FP16's maximum.

The run's acceptance check rejected the output automatically. A small patch computes the scores in FP32 instead. After it, 8 runs on the same GPU matched the reference on all 100 requests.

This is not a new bug; it has been reported before for Qwen2-family models in FP16 (see [Prior reports](#prior-reports)). What this incident adds is an independent reproduction:
- it happened in an ordinary configuration;
- nothing crashed or warned;
- it was caught by comparing outputs with a reference, not by monitoring the process;
- the evidence for every step is kept.

## What I was running

| | |
| --- | --- |
| Model | Qwen2.5-1.5B-Instruct as a dense FP16 derivative, dequantized from `mlx-community/Qwen2.5-1.5B-Instruct-4bit` at revision `8b403126`. Before inference, the five pinned files were recreated byte for byte on the GPU host. |
| Workload | 100 Banking77 test requests, 25 in each of 4 intents. Fixed prompt and chat template (SHA-256 `d5495a1e…`). The model answers 1–4, and the answer is mapped to a label. |
| Decoding | Greedy, at most 4 new tokens, batch size 8 |
| Runtime | PyTorch 2.8.0+cu128, Transformers 4.57.1, `torch_dtype=float16`, `attn_implementation="eager"`, CUDA 12.8, driver 595.112.07 |
| Reference | The same FP16 model files on an Apple M2 with MLX, batch size 1 |
| Acceptance check, fixed before the run | At least 95% valid answers, at most 5% disagreement with the reference, accuracy at least 65% and within 3 points of the reference |

## What failed

The first run (`evidence/milestone3/nvidia-reference/raw/reference/run-0.json`) produced `!!!!` for all 100 requests:
- No exception was raised.
- Input token counts matched the reference exactly (14,496).
- Every output used all 4 new tokens: 400 in total, against 200 when the model answers normally (a digit and an end token).
- Valid answers: 0 of 100. Agreement with the reference: 0 of 100.

## Why it was easy to miss

- **Nothing crashed.** The process exited normally and wrote well-formed JSON.
- **The output is ordinary text.** A pipeline that stores model replies without validating them would have saved 100 rows of `!!!!` as answers.
- **Nothing obvious changed.** The weights were byte-identical and the prompt and tokens were identical. Only the GPU attention arithmetic differed.
- **The same files worked on the M2.** The difference was in the runtime, not the model.
- **FP16 looked like a safe choice.** The model's own config declares BF16. The derivative was exported as FP16 (`--dtype float16` in `data/shared-model-lock.json`) so that both machines could run identical bytes. FP16 has more mantissa bits than BF16 but a much smaller range, and that range is what overflowed.

## How it was caught

The benchmark harness (`worker/pod_benchmark.py`, lines 47–51) computes validity, accuracy and disagreement with the reference for every run, and stops if the pre-registered thresholds fail. It rejected run 0, kept its outputs, and refused to start the remaining repetitions (`execution-history/steppe-operation.log`).

Steppe's sampling audit (`steppe/audit.py`) was written in December, after this incident. Replayed on the saved outputs, it also rejects this run: all 10 sampled answers mismatch.

## Root cause

The upstream eager attention in Transformers 4.57.1 computes:

```python
attn_weights = torch.matmul(query, key_states.transpose(2, 3)) * scaling
```

With FP16 query and key, the matrix product is rounded to FP16 before the 1/√128 scale is applied. A diagnostic on synthetic input, on the same GPU (`raw/attention-diagnostic.json`), found unscaled scores up to 262,995 in the first attention layer. FP16's maximum is 65,504. After scaling, the same scores would have been 23,246, well within range.

Once a score becomes infinite, softmax produces NaN, and NaN reaches the logits. Under greedy decoding, `argmax` over all-NaN logits returns index 0, and token 0 in the Qwen2.5 vocabulary is `!`. That explains `!!!!`: four steps, each choosing token 0, and never the end token. This last step is inferred from the token counts and the vocabulary; it was not instrumented directly.

The arithmetic reproduces without the model, using NumPy only:

```python
import numpy as np
q = np.full((1, 128), 46.0, dtype=np.float16)
k = np.full((1, 128), 46.0, dtype=np.float16)
s = 128 ** -0.5
print((q @ k.T) * np.float16(s))                                   # [[inf]]  46*46*128 = 270,848
print((q.astype(np.float32) @ k.T.astype(np.float32)) * s)         # [[23939.8]]
print((q * np.float16(s)) @ k.T)                                    # [[23940.]]  scaling first also fits
```

## How it was diagnosed

1. **Rule out the inputs.** The token counts matched the reference exactly, so the prompt and tokenizer were not the cause.
2. **Rule out the model files.** All five file hashes had been verified before inference, so the weights were not the cause.
3. **Test the arithmetic on synthetic input.** On the same GPU, query and key projections were finite, but the unscaled FP16 scores were not.
4. **Avoid tuning to the test.** No held-out request was used in the diagnosis (`"heldout_examples_used": false` in `raw/numerical-regression.json`).

## How it was corrected

`worker/safe_attention.py` replaces only the score computation: Q and K are upcast to FP32 before the product, and the softmax output is cast back to FP16. Weights, projections, values and the output stay FP16.

The change is recorded as runtime contract version 2 (`control/runtime-correction.json`):
- The model bytes did not change.
- The acceptance thresholds did not change.
- The rejected run is kept and excluded from the results, not deleted.

Other fixes would also work: scaling the query first, BF16, or a fused attention kernel. They were not tested here. Whether Transformers' default SDPA attention would have overflowed on this GPU was also not tested. In the Qwen2-7B report below, SDPA and FlashAttention-2 in FP16 did not.

## Prior reports

These were found after the incident. All describe the same class of failure: FP16 attention scores in Qwen2-family eager attention leaving the FP16 range.

- **Transformers PR [#33317](https://github.com/huggingface/transformers/pull/33317)**, September 2024, closed without merging.
  - Model: Qwen2-7B with eager attention in FP16. Perplexity was NaN.
  - SDPA and FlashAttention-2 were finite in FP16.
  - The proposed fix casts q and k to FP32 before the product, the same fix used here.
- **Transformers issue [#51079](https://github.com/huggingface/transformers/issues/51079)**, November 2026.
  - Model: Qwen2.5-0.5B, eager FP16.
  - Trigger: left padding makes the attention mask round to −inf. Fully masked rows become NaN, and generation repeats token 0.
  - The trigger differs from this incident, but the symptom is the same.
- **Transformers issue [#52103](https://github.com/huggingface/transformers/issues/52103)**, December 2026.
  - Model: Qwen2-VL and Qwen2.5-VL eager attention.
  - Q·Kᵀ is computed in the model dtype, and QKV bias makes the scores large enough to overflow in FP16.

None of these change the incident's lesson for operators: a run can be numerically broken while every process-level signal looks healthy.

## What the corrected runs showed

There were 8 runs on the same GPU and configuration: 4 through the direct handler and 4 through Steppe's durable command-line runner.
- **Agreement:** every label in every run matched the M2 reference, 100 of 100. All 8 runs were identical to each other.
- **Accuracy:** 91 of 100 labels matched Banking77's own labels. The same 9 requests were wrong in every run and in the reference. Accuracy describes the model, and agreement describes the infrastructure.
- **Recovery:** a completed checkpoint was replayed with zero new model calls.
- **Cost:** $0.15 for the whole session, including setup and this failure.

These are repeats of one configuration on one GPU. They show the fix holds on that machine. They do not estimate how often other GPUs or serving stacks disagree.

## What Steppe's checks catch, and what they miss

**Caught:**
- Invalid or unparseable outputs.
- Answers that differ from a trusted reference on the compared items.
- Answers changed after the provider committed to them.

**Missed:**
- Numerical drift too small to change a short label. These labels are a coarse signal; logprobs or long greedy generations are more sensitive.
- Errors the reference shares. Here the GPU and the M2 were wrong on the same 9 requests.
- Which model or hardware actually ran.
- Errors outside a sample, when only a sample is re-checked. The detection probability is in `steppe/audit.py`.

## Inspect or reproduce it

No GPU is needed to inspect the evidence:

```sh
python3 scripts/verify_nvidia_experiment.py      # recomputes the accepted runs, hashes and rejection
python3 -m steppe check --provider replay --label fp16-failure --model Qwen2.5-1.5B \
  --replay evidence/milestone3/nvidia-reference/raw/reference/run-0.json   # 0% agreement, REJECT
```

To reproduce the failure itself, you need a CUDA GPU and the recipe in `docs/milestone3/NVIDIA-RUNBOOK.md`. Run the pinned model with the original eager FP16 attention, then with `worker/safe_attention.py` enabled.

Related work on numerical precision and reproducibility of LLM inference is collected in [docs/study/protocol.md](study/protocol.md). <!-- site:omit -->
