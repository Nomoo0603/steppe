# Which checks catch which faults: results

**Measured on a CPU, with injected (synthetic) faults, on 29 December 2026. This is not a GPU benchmark, and it does not say how often real GPUs fail.** All 56 pre-registered runs finished: the reference R, 6 harmless differences, 9 fixed faults and 40 single bit flips. Faults, thresholds and metrics are the ones fixed in the [pre-registration](preregistration.md) before any run (config SHA-256 `0be42976…`). Nothing was changed after the results were seen. The analyses marked exploratory below were not pre-registered.

Output agreement is not model identity, hardware authenticity or correctness.

## In short

- **Labels (C1)** raised no false alarm and caught 18 of 49 faults: every fault that changed a label and none that did not. It missed BF16 weights, INT8 weights and 29 of the 30 mantissa or activation bit flips.
- **First-token logprobs (C2), at the pre-registered 0.1 nats,** also raised no false alarm and caught 26 of 49: 8 more than labels. At 0.01 nats it caught 42 but alarmed on 3 of the 6 harmless differences.
- **Long output (C3)** caught 29 of 49 but alarmed on 3 of 6 harmless differences.
- **Intermediate hashes (C4)** caught 45 of 49 but alarmed on 2 of 6 harmless differences: FP32 compute and a different attention kernel. Exact bits change whenever the arithmetic changes, even when the answers do not.
- **Four faults changed nothing any check could see.** Each was a bit flip in the last decoder layer at a prompt position other than the last. No later computation reads that value, so no output changed.
- **On this CPU, small faults and harmless differences overlap in logprob size.** The ten weight-mantissa flips moved first-token logprobs by 0.016 to 0.094 nats. The harmless differences moved them by up to 0.078. No threshold separates the two.
- **The extra checks cost almost nothing on top of the answers.** Logits and hidden-state hashes added no time beyond run-to-run noise. The long output is a second generation and doubles the time. Comparing one run with R takes under 0.1 ms for any check.

<!-- generated:start -->

### Catch rate and false alarms

| Check | Faults caught | False alarms on harmless differences | Faults that changed no label, caught |
| --- | --- | --- | --- |
| C1 labels | 18 of 49 | 0 of 6 | 0 of 31 |
| C2 first-token logprobs | 26 of 49 | 0 of 6 | 8 of 31 |
| C3 long output | 29 of 49 | 3 of 6 | 11 of 31 |
| C4 intermediate hashes | 45 of 49 | 2 of 6 | 27 of 31 |

C2 at the secondary 0.01-nat threshold: 42 of 49 faults caught, 3 of 6 false alarms.

### By fault class

| Fault class | C1 labels | C2 first-token logprobs | C3 long output | C4 intermediate hashes |
| --- | --- | --- | --- | --- |
| quantized weights | 1 of 2 | 2 of 2 | 2 of 2 | 2 of 2 |
| single bit flip in activations | 1 of 20 | 7 of 20 | 5 of 20 | 16 of 20 |
| single bit flip in weights | 10 of 20 | 10 of 20 | 15 of 20 | 20 of 20 |
| swapped weights | 1 of 1 | 1 of 1 | 1 of 1 | 1 of 1 |
| wrong attention settings | 3 of 3 | 3 of 3 | 3 of 3 | 3 of 3 |
| wrong chat template | 2 of 2 | 2 of 2 | 2 of 2 | 2 of 2 |
| wrong precision | 0 of 1 | 1 of 1 | 1 of 1 | 1 of 1 |

### Every fixed fault and harmless difference

| Condition | Labels changed | C1 labels | C2 first-token logprobs | C3 long output | C4 intermediate hashes | Largest logprob difference (nats) | Long outputs changed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1-repeat | 0 of 100 | no | no | no | no | 0.0000 | 0 of 100 |
| H2-batch1 | 0 of 100 | no | no | alarm | no | 0.0154 | 1 of 100 |
| H3-threads1 | 0 of 100 | no | no | no | no | 0.0000 | 0 of 100 |
| H4-fp32 | 0 of 100 | no | no | alarm | alarm | 0.0631 | 2 of 100 |
| H5-sdpa | 0 of 100 | no | no | alarm | alarm | 0.0780 | 1 of 100 |
| H6-nocache | 0 of 100 | no | no | no | no | 0.0000 | 0 of 100 |
| F1-fp16-eager | 100 of 100 | alarm | alarm | alarm | alarm | 0.0000 (400 non-finite) | 100 of 100 |
| F2-bf16 | 0 of 100 | no | alarm | alarm | alarm | 0.6618 | 18 of 100 |
| F3-no-template | 100 of 100 | alarm | alarm | alarm | alarm | 23.6087 | 100 of 100 |
| F4-system-prompt | 2 of 100 | alarm | alarm | alarm | alarm | 3.8333 | 66 of 100 |
| F5-no-mask | 12 of 100 | alarm | alarm | alarm | alarm | 7.8093 | 79 of 100 |
| F6-rope-theta | 5 of 100 | alarm | alarm | alarm | alarm | 12.0918 | 83 of 100 |
| F7-int8 | 0 of 100 | no | alarm | alarm | alarm | 0.8121 | 15 of 100 |
| F8-int4 | 6 of 100 | alarm | alarm | alarm | alarm | 7.0756 | 94 of 100 |
| F9-swap-layers | 55 of 100 | alarm | alarm | alarm | alarm | 9.2157 | 92 of 100 |

### Single bit flips, 10 trials each

| Kind | Trials that changed a label | C1 labels | C2 first-token logprobs | C3 long output | C4 intermediate hashes |
| --- | --- | --- | --- | --- | --- |
| B1-weight-exponent | 10 of 10 | 10 of 10 | 10 of 10 | 10 of 10 | 10 of 10 |
| B2-weight-mantissa | 0 of 10 | 0 of 10 | 0 of 10 | 5 of 10 | 10 of 10 |
| B3-activation-exponent | 1 of 10 | 1 of 10 | 7 of 10 | 5 of 10 | 8 of 10 |
| B4-activation-mantissa | 0 of 10 | 0 of 10 | 0 of 10 | 0 of 10 | 8 of 10 |

### Time, measured on R (100 requests, 4 CPU threads)

| Step | Seconds |
| --- | --- |
| Answers alone | 101.4 |
| Answers with first-token logits (C2) | 99.4 (-2.0) |
| Answers with logits, hidden states and hashing (C4) | 98.6 (-0.8) |
| Long output, a second generation (C3) | 108.3 |

Comparing one run with R takes 0.016 ms for C1 labels, 0.063 ms for C2 first-token logprobs, 0.051 ms for C3 long output, 0.018 ms for C4 intermediate hashes.

Config SHA-256 `0be4297604623611002ee5b5c4dbb61c9b0e486afe499afee80226d3fee5c186`. Missing runs: none.

<!-- generated:end -->

## Every miss

A miss is a fault trial where the check did not alarm.

- **C1 labels, 31 misses:** F2-bf16, F7-int8, all 10 weight-mantissa flips, 9 of the 10 activation-exponent flips (every seed but 5), and all 10 activation-mantissa flips. None of these changed a label.
- **C2 first-token logprobs at 0.1 nats, 23 misses:** all 10 weight-mantissa flips, the activation-exponent flips with seeds 0, 2 and 6, and all 10 activation-mantissa flips.
- **C3 long output, 20 misses:** the weight-mantissa flips with seeds 3, 4, 5, 7 and 9, the activation-exponent flips with seeds 0, 2, 4, 6 and 8, and all 10 activation-mantissa flips.
- **C4 intermediate hashes, 4 misses:** the activation flips with seeds 0 and 2, in both the exponent (B3) and mantissa (B4) series. These flips hit the output of the last decoder layer at a prompt position near, but not at, the end. Only the last position feeds the answer, and later tokens read the last layer's input, not its output. No compared output changed, so no check could catch them. One of them (B3 seed 2) turned the value into NaN in the long-output prompt, and still nothing downstream changed.

False alarms:

- **C1 labels and C2 at 0.1 nats:** none.
- **C2 at 0.01 nats:** batch size 1 (0.0154 nats), FP32 compute (0.0631) and SDPA attention (0.0780).
- **C3 long output:** batch size 1 (1 of 100 outputs changed), FP32 compute (2 of 100) and SDPA attention (1 of 100).
- **C4 intermediate hashes:** FP32 compute and SDPA attention.

## What this decides for `steppe accept`

`accept` compares a rented machine's answers with a reference recorded on different hardware. A check that alarms on harmless differences would make it return healthy machines.

- **Labels decide the answers check.** They raised no false alarm here, and the CPU reference R agrees with the November GPU run on all 100 labels and raw answers (exploratory, below). The cost is plain in the table: labels catch faults that change an answer and miss faults that do not.
- **Logprobs are not used for a verdict yet.** At 0.1 nats they caught 8 more faults with no false alarm on this CPU. But the November GPU reference recorded no logprobs, and the harmless differences here already reached 0.078 nats of the 0.1 allowed. Across different hardware the harmless gap is unmeasured. `accept` keeps the threshold empty until a GPU reference with logprobs exists and that gap has been measured.
- **Long outputs and hashes are not used for a verdict.** Both alarmed on harmless changes in the arithmetic, which is exactly what differs between one machine and another.

This choice follows from the pre-registered numbers. No threshold was moved.

## Exploratory, not pre-registered

- **R agrees with the November references.** Its labels match the November M2 reference ([evidence/milestone3/local-fp16.json](../../evidence/milestone3/local-fp16.json)) on 100 of 100. Its labels and raw answers match the November NVIDIA run under the safe runtime (`reference-stable-eager/run-1.json`) on 100 of 100.
- **The November failure reproduces on a CPU.** F1, FP16 eager attention without the FP32-score fix, answered `!!!!` to all 100 requests here, as the November NVIDIA incident run did (`reference/run-0.json`). The failure follows the software setting on two different kinds of hardware.
- **Timing noise is larger than the cost of logits and hashes.** Answers with logits ran 2.0 s faster than answers alone, and answers with hidden states 0.8 s faster still. Each step was timed once, so these differences are noise, and the extra cost of logits and hashes is too small to see here.

## Limits

- One small model, one CPU, one workload. The faults were injected, so their mix was chosen, not observed in the field. A catch rate here is not a field failure rate.
- Six harmless differences are few. Zero false alarms in 6 is weak evidence of a low rate.
- The harmless differences were all on the same CPU. Differences between real GPUs may be larger.
- A single bit flip is one kind of hardware fault. Faults that come and go, or that grow with heat or load, were not tested here.
- R is itself a CPU run. It stands for a trusted reference.

## Data

- Every run's raw outputs: [evidence/catch-study/raw/](../../evidence/catch-study/raw/). Any other threshold can be recomputed from them.
- The summary: [evidence/catch-study/summary.json](../../evidence/catch-study/summary.json).
- The tables above are generated by `python3 scripts/catch_study_report.py`. `tests/test_catch_study.py` checks that they match the saved runs.

## Follow-up

- [Checking long answers by reading them](long-answer-results.md), pre-registered after these runs had been seen. The trusted model read each saved long output and scored every token. It caught 23 of 49 faults with no false alarm, below its pass mark of more than 26, and added no catch over first-token logprobs.
