# Study protocol: does a frozen workload reproduce across GPUs and inference providers?

**Paused on 29 December 2026.** The owner paused this study in favour of two steps that come first: measuring which checks catch which faults, for free on a CPU ([docs/catch-study/](../catch-study/)), and a plan-only census of rented GPUs ([docs/census/plan.md](../census/plan.md)). This page is kept unchanged below so the study can resume.

Status: **designed, not started.** No GPU has been rented and no paid API has been called for this study. Running it needs an explicit budget approval.

## Question

When the same open model is run on the same public inputs with greedy decoding, how often do the answers differ across:
- GPU types;
- serving stacks;
- inference providers?

When they differ, can the cause be narrowed to precision, kernels, batching, templates or quantization? A second, practical question: is such a test useful to the people who operate GPUs?

## What is already known

- **Temperature 0 is not deterministic on serving endpoints.** The main cause is kernels that are not batch-invariant: a request's numbers depend on what it is batched with ([Thinking Machines, "Defeating Nondeterminism in LLM Inference", 2025](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/)). vLLM and SGLang now offer batch-invariant or deterministic modes at some throughput cost.
- **Precision and hardware change greedy outputs.** In BF16, a 7B reasoning model varied by up to 9% in accuracy across GPU type, GPU count and batch size; FP32 reduced the effect ([Yuan et al., 2025, arXiv:2506.09501](https://huggingface.co/papers/2506.09501)). The paper's first-divergence index is a useful metric here.
- **Providers serving "the same" model can differ.** Model-equality testing found 11 of 31 Llama endpoints differing from the reference weights in 2024 ([Gao et al., ICLR 2025](https://arxiv.org/abs/2410.20247)). Classifiers could not reliably detect FP8 or INT8 substitution from text alone ([Cai et al., 2025](https://arxiv.org/abs/2504.04715)). Independent indexes such as [Vals.ai's](https://www.vals.ai/benchmarks/inference_provider) and Artificial Analysis's report provider-level accuracy gaps on some benchmarks.
- **Stronger verification exists but needs cooperation.** Activation commitments ([TOPLOC](https://arxiv.org/abs/2501.16007)), refereed delegation ([Verde](https://arxiv.org/abs/2502.19405)), proofs (zkLLM) and hardware attestation each verify more than output agreement can, and each needs the provider's participation.
- **FP16 eager attention can overflow in Qwen2-family models** ([transformers#33317](https://github.com/huggingface/transformers/pull/33317), [#51079](https://github.com/huggingface/transformers/issues/51079), [#52103](https://github.com/huggingface/transformers/issues/52103)). This is the failure in [the incident report](../fp16-attention-incident.md).

Some of these were read only through abstracts or mirrors. Check numbers against the originals before citing them.

## What this study adds

**A small, open, reproducible measurement with the evidence kept:**
- per-item agreement with a controlled reference;
- a measured noise floor;
- the same harness usable by an operator on their own GPU.

It does not try to establish model identity or misconduct.

## Design

### Tier A: hardware (operator-run, frozen artifact)

- **Model.** The pinned Qwen2.5-1.5B FP16 derivative: hash-locked, already recreated byte for byte on NVIDIA. It is not served by any shared API, so it is used only where an operator runs it.
- **Configurations.** For each available GPU:
  1. FP32 attention scores, the current contract. The operator kit runs this today.
  2. Native FP16 eager, to test whether the failure reproduces.
  3. SDPA.
  4. BF16, if the artifact policy allows a separately locked BF16 export.

  Configurations 2–4 need a small, versioned worker option that does not exist yet. Batch sizes 1 and 8.
- **Runner.** `worker/` and the operator kit in `pilot/`. Each operator runs it on their own hardware.
- **First target.** One GPU at a Mongolian data centre ([pilot guide](../pilot/README.md)), plus any GPU an engineer offers.

### Tier B: providers (shared APIs, common open model)

- **Model.** Llama-3.1-8B-Instruct.
  - As of 22 December 2026 it was listed by at least three providers on Hugging Face Inference Providers (Amazon Bedrock, CoreWeave, DeepInfra), with OpenRouter listing a similar set.
  - Its BF16 reference fits on one 24 GB GPU.
  - gpt-oss models have more providers but add confounds: native MXFP4 weights, a different prompt format, and a reasoning-effort setting.
- **Reference.** The same weights run by me, twice: Transformers BF16 with SDPA, and FP32. The spread between them is the reference noise floor.
- **Runner.** `python3 -m steppe check` with:
  - `--system` (an explicit system message, so no template inserts its own default);
  - `--logprobs 5` where supported;
  - `--route-provider` on OpenRouter (pins one upstream endpoint and disables fallbacks).
  - Every call records prompt token counts, finish reason, served model and the first token's top logprobs.

### Workloads

| Set | Size | Signal | Status |
| --- | --- | --- | --- |
| Banking77, 4 intents | 100 | Label agreement | Runs today; reference exists for Qwen |
| Banking77, 77 intents | 3,080 | Label agreement with smaller margins | Prepared and hashed (`data/expanded-workload-lock.json`). The prompt must first be calibrated on the 154 training rows, never on test rows. |
| Long greedy generation | about 200 public prompts, 128 tokens | First-divergence position | To prepare |
| Stress inputs | long prompts, padded batches | Invalid-output rate | To prepare |

**Short labels are a coarse signal.** A label flips only when the top two choices are within numerical noise. So label agreement catches catastrophic failures (overflow, wrong template, wrong model) but has little power against small kernel or quantization differences. That is why logprobs and first-divergence positions are included. Agreement is also reported by the reference's confidence margin.

### Repeats and noise floor

- **Same endpoint:** each item is run 5 times, spread across different times and request concurrency.
- **Reference:** the reference is run in two configurations.
- **Attribution:** only differences larger than both floors are attributed to anything.

### Statistics

- **Unit:** the item.
- **Agreement and accuracy:** reported with Wilson 95% intervals. With no disagreements in *n* items, the upper bound is about 3/*n*: 3.7% for 100 and 0.12% for 3,080.
- **Accuracy differences:** tested with exact McNemar on discordant items.
- **Repeat stability:** the share of items whose label changes across repeats.
- **Tool:** `python3 -m steppe agreement` computes all of these from saved runs. See [evidence/milestone5/agreement-recorded-runs.md](../../evidence/milestone5/agreement-recorded-runs.md) for its output on the existing real runs.

### Controls

- Temperature 0 and top_p 1, fixed max_tokens, an explicit system message and one provider per run.
- Prompt token counts are compared with the reference tokenizer, to catch template differences.
- Each provider's self-reported quantization is recorded as reported, without being verified.
- Everything is frozen before any paid call: the prompt set, reference hashes, metrics and thresholds. Fault-injected cases stay labelled.

## What the results can and cannot say

**Can say:**
- This endpoint differs from the reference beyond the noise floor on these items.
- It returns invalid output at this rate.
- These GPU or stack configurations agree with each other.

**Cannot say, without provider cooperation:**
- Which model or precision is being served.
- Whether hardware, kernels, quantization or templates caused a difference.
- Whether anyone acted in bad faith.

Differences will be reported as differences. A provider that can recognise audit prompts could treat them specially, so prompts should be rotated and kept unseen.

## Cost and authorization

This is an estimate to check against current price pages before approval.
- **Input:** the 77-intent prompt is about 550 tokens, plus the request. That is roughly 1.9 million input tokens per pass over 3,080 items.
- **Passes:** 4 providers × 5 repeats is 20 passes.
- **Provider cost:** at small-model list prices of a few cents per million input tokens, that is a few dollars.
- **Reference GPU:** 1–2 hours on one 24 GB GPU.

The priced plan for a first full run, with checked prices and sources, is [plan.md](plan.md).

**Nothing here is authorized yet.** Paid calls need my explicit approval of a budget, and so do GPU rentals and publishing any provider's results. Providers named in results should be told first.

## Already runnable today, at no cost

```sh
python3 -m steppe agreement --help                      # analysis of saved runs
python3 -m steppe check --provider replay --help        # offline harness
python3 -m unittest tests.test_check tests.test_study   # harness and statistics tests
```
