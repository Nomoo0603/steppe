# Which checks catch which faults: pre-registration

**Status: pre-registered on 29 December 2026, before any run of the pinned model.** Nothing below has run yet. Results will go in `evidence/catch-study/` and in a results page next to this one.

**Added after the runs, 29 December 2026:** all 56 runs finished. The results are in [results.md](results.md). Nothing else on this page was changed.

The machine-readable version is [data/catch-study.json](../../data/catch-study.json). Its SHA-256, over the canonical JSON (sorted keys, no spaces), is:

`0be4297604623611002ee5b5c4dbb61c9b0e486afe499afee80226d3fee5c186`

`scripts/catch_study.py` refuses to run if the config no longer matches this hash. Faults, thresholds and metrics are not changed after results are seen. Any later analysis is reported separately and labelled exploratory.

## Question

Steppe's recorded failure was caught by comparing answers with a reference. Which kinds of fault does each check catch, how often does it raise a false alarm on harmless differences, and what does it cost to run?

This is measured on a CPU, with faults injected on purpose. It is not a GPU benchmark, and it does not say how often real GPUs fail. That is the question of the [census plan](../census/plan.md).

## Model and workload

- **Model:** the pinned FP16 Qwen2.5-1.5B-Instruct derivative, artifact `3a80dae0…` in [data/shared-model-lock.json](../../data/shared-model-lock.json). Every pinned file hash must match before the model loads. If any differs, the study stops; no other checkpoint is used.
- **Requests:** the 100 Banking77 requests in [data/banking77-evaluation.json](../../data/banking77-evaluation.json), checked against the pinned dataset hash.
- **Answer prompt:** the pinned classification prompt inside the pinned chat template, greedy, at most 4 new tokens. This is the same prompt as the November run.
- **Long prompt:** "Rewrite this customer request as one short, formal sentence. Request: " plus the request, in the same template, greedy, 32 new tokens.
- **Runtime:** CPU, PyTorch 2.8.0, Transformers 4.57.1, 4 threads, batch 8, left padding.

## Reference run R

The accepted runtime contract v2, on CPU: FP16 weights and compute, eager attention with FP32 attention scores ([worker/safe_attention.py](../../worker/safe_attention.py)), batch 8, KV cache on, pinned chat template.

## Harmless differences: a check should not alarm

| Id | Change |
| --- | --- |
| H1-repeat | An identical second run of R |
| H2-batch1 | Batch size 1 instead of 8, so no padding |
| H3-threads1 | 1 CPU thread instead of 4 |
| H4-fp32 | FP32 compute from the same FP16 weights |
| H5-sdpa | PyTorch SDPA attention instead of eager with FP32 scores |
| H6-nocache | KV cache off |

## Faults: a check should alarm

| Id | Class | Change |
| --- | --- | --- |
| F1-fp16-eager | Wrong attention settings | FP16 eager attention without the FP32-score fix: the recorded failure class |
| F2-bf16 | Wrong precision | BF16 weights and compute |
| F3-no-template | Wrong chat template | Prompt sent as raw text, with no chat template |
| F4-system-prompt | Wrong chat template | System message "You are a helpful assistant." instead of the template's default |
| F5-no-mask | Wrong attention settings | Attention mask left out, so left padding is attended to |
| F6-rope-theta | Wrong attention settings | rope_theta 10000 instead of 1000000 |
| F7-int8 | Quantized weights | Decoder linear weights rounded through symmetric int8, per output channel |
| F8-int4 | Quantized weights | Decoder linear weights rounded through symmetric int4, groups of 128 |
| F9-swap-layers | Swapped weights | MLP weights of decoder layers 13 and 14 swapped |

**Single bit flips: 10 trials each, seeds 0 to 9.** Draws use `random.Random(seed)` from the Python standard library.

| Id | Where | Bit |
| --- | --- | --- |
| B1-weight-exponent | One element of one decoder linear weight, drawn uniformly over all their elements | 14, the top exponent bit of FP16 |
| B2-weight-mantissa | As B1 | 0, the lowest mantissa bit |
| B3-activation-exponent | One element of the residual stream after one decoder layer, at one of the last 16 prompt positions of one request, during prefill of both prompts | 14 |
| B4-activation-mantissa | As B3 | 0 |

Weight flips are compared on all 100 requests. Activation flips are compared on the batch of 8 that holds the drawn request.

## The four checks and their alarms

| Check | What is compared with R | Alarm |
| --- | --- | --- |
| C1 labels | The label parsed from the 4-token answer, as `worker/handler.py` parses it | Any label differs. An invalid answer counts as a difference. |
| C2 first-token logprobs | Log-probabilities, in FP32, of the tokens 1, 2, 3 and 4 at the first answer position | The largest absolute difference is above 0.1 nats, or any value is not finite. The same with 0.01 nats is reported alongside. |
| C3 long output | The 32-token greedy output for the long prompt | Any token sequence differs |
| C4 intermediate hashes | SHA-256 of the FP16 hidden state at the last prompt position, at hidden-state indices 7, 14, 21 and 28 (28 is after the final norm) | Any hash differs |

## What is reported

- **Catch rate** for each check: the fault trials that alarm, out of 49 (9 fixed faults and 40 bit-flip trials). It is also given by fault class, and split by whether the fault changed any label.
- **False alarm rate** for each check: the harmless conditions that alarm, out of 6.
- **Time**, measured on R after one untimed warm-up batch: seconds for the 100 answers alone, then the extra seconds for logits (C2), for hidden states and hashing (C4), and for the long output (C3).
- **Raw outputs** of every run, so any other threshold can be recomputed.

## Limits, stated before the results

- One small model, one CPU, one workload. The faults are injected, so their mix is chosen, not observed in the field. A catch rate here is not a field failure rate.
- R is itself a CPU run. It stands for a trusted reference; it is not the November M2 reference.
- C4 compares exact bits, so any harmless numerical change will trip it. That is expected and is measured by the false alarm rate.
- Six harmless conditions are few. A false alarm rate of 0 of 6 is weak evidence of a low rate.
- Output agreement is not model identity, hardware authenticity or correctness.
