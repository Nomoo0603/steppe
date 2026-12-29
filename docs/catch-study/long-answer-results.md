# Checking long answers by reading them: results

**Result: failed.** The check caught 23 of 49 faults. Its pre-registered pass mark needed more than 26, the number first-token logprobs caught. It raised no false alarm on the 6 harmless differences and caught both compressed models. As pre-registered, the threshold is not moved, and `steppe accept` stays with short answers.

This is a follow-up to the [catch study](results.md), [pre-registered](long-answer-preregistration.md) before any score was computed. The 56 catch-study runs had already been seen. **Measured on a CPU, on outputs from faults injected on purpose; not a GPU benchmark.** Output agreement is not model identity, hardware authenticity or correctness.

## What was done

The trusted model, the pinned FP16 model on a CPU under the safe runtime, read every saved long output in one forward pass per request. For each supplied token it scored how far the token was from its own top choice: its largest logit minus its logit for the supplied token. That is the greedy token margin of Token-DiFR (Karvonen, Reuter, Rinberg, Marks, Garriga-Alonso and Warr, 2025, arXiv 2511.20621; code [token-difr](https://github.com/adamkarvonen/token-difr), MIT). Steppe reimplemented it for the pinned model in `scripts/long_answer_check.py`, because token-difr targets vLLM and hosted APIs. A run's statistic is its largest token score. The threshold is twice the largest statistic among the calibration runs (R, H1-repeat, H3-threads1 and H5-sdpa). The other 52 runs were the test.

## Pass mark

<!-- generated:start -->

**Threshold:** 0.0312 (twice the largest calibration statistic). **Result: failed.**

| Pass mark | Met |
| --- | --- |
| no alarm on the 6 harmless differences | yes |
| F7-int8 and F8-int4 both alarm | yes |
| more than 26 of 49 faults alarm | no |

Faults caught: 23 of 49. False alarms: 0 of 6.

| Run | Role | Largest token score | Alarm | Exact-match rate | Mean token score | Tokens | Read seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R | calibration | 0.0000 | no | 1.0000 | 0.00000 | 1390 | 86.1 |
| H1-repeat | calibration | 0.0000 | no | 1.0000 | 0.00000 | 1390 | 86.1 |
| H2-batch1 | test | 0.0000 | no | 1.0000 | 0.00000 | 1391 | 85.6 |
| H3-threads1 | calibration | 0.0000 | no | 1.0000 | 0.00000 | 1390 | 86.1 |
| H4-fp32 | test | 0.0156 | no | 0.9993 | 0.00001 | 1390 | 85.4 |
| H5-sdpa | calibration | 0.0156 | no | 0.9993 | 0.00001 | 1390 | 86.6 |
| H6-nocache | test | 0.0000 | no | 1.0000 | 0.00000 | 1390 | 86.1 |
| B1-weight-exponent-s0 | test | 33.8711 | alarm | 0.3103 | 4.96297 | 3181 | 107.3 |
| B1-weight-exponent-s1 | test | 40.6797 | alarm | 0.6057 | 2.20178 | 1537 | 100.2 |
| B1-weight-exponent-s2 | test | 24.4497 | alarm | 0.8105 | 0.42490 | 1483 | 86.0 |
| B1-weight-exponent-s3 | test | 26.6777 | alarm | 0.2453 | 3.75975 | 3200 | 117.2 |
| B1-weight-exponent-s4 | test | 25.6680 | alarm | 0.5826 | 1.62288 | 3062 | 98.1 |
| B1-weight-exponent-s5 | test | 29.2529 | alarm | 0.4321 | 3.70233 | 1363 | 83.7 |
| B1-weight-exponent-s6 | test | 40.4297 | alarm | 0.8467 | 1.39035 | 1663 | 105.6 |
| B1-weight-exponent-s7 | test | 31.5820 | alarm | 0.4138 | 3.61927 | 3200 | 104.7 |
| B1-weight-exponent-s8 | test | 30.5840 | alarm | 0.3411 | 3.52806 | 1985 | 98.0 |
| B1-weight-exponent-s9 | test | 38.5391 | alarm | 0.5728 | 3.89256 | 2116 | 106.9 |
| B2-weight-mantissa-s0 | test | 0.0156 | no | 0.9993 | 0.00001 | 1390 | 86.6 |
| B2-weight-mantissa-s1 | test | 0.0156 | no | 0.9993 | 0.00001 | 1391 | 85.6 |
| B2-weight-mantissa-s2 | test | 0.0156 | no | 0.9993 | 0.00001 | 1392 | 85.6 |
| B2-weight-mantissa-s3 | test | 0.0000 | no | 1.0000 | 0.00000 | 1390 | 86.1 |
| B2-weight-mantissa-s4 | test | 0.0000 | no | 1.0000 | 0.00000 | 1390 | 86.1 |
| B2-weight-mantissa-s5 | test | 0.0000 | no | 1.0000 | 0.00000 | 1390 | 86.1 |
| B2-weight-mantissa-s6 | test | 0.0156 | no | 0.9993 | 0.00001 | 1391 | 86.1 |
| B2-weight-mantissa-s7 | test | 0.0000 | no | 1.0000 | 0.00000 | 1390 | 86.1 |
| B2-weight-mantissa-s8 | test | 0.0156 | no | 0.9986 | 0.00002 | 1390 | 85.4 |
| B2-weight-mantissa-s9 | test | 0.0000 | no | 1.0000 | 0.00000 | 1390 | 86.1 |
| B3-activation-exponent-s0 | test | 0.0000 | no | 1.0000 | 0.00000 | 122 | 6.5 |
| B3-activation-exponent-s1 | test | 0.3125 | alarm | 0.9748 | 0.00538 | 119 | 6.8 |
| B3-activation-exponent-s2 | test | 0.0000 | no | 1.0000 | 0.00000 | 90 | 6.6 |
| B3-activation-exponent-s3 | test | 0.0312 | no | 0.9914 | 0.00027 | 116 | 6.7 |
| B3-activation-exponent-s4 | test | 0.0000 | no | 1.0000 | 0.00000 | 109 | 7.0 |
| B3-activation-exponent-s5 | test | 23.3984 | alarm | 0.9380 | 0.49482 | 129 | 7.2 |
| B3-activation-exponent-s6 | test | 0.0000 | no | 1.0000 | 0.00000 | 113 | 7.0 |
| B3-activation-exponent-s7 | test | 0.7500 | alarm | 0.9815 | 0.01143 | 108 | 6.5 |
| B3-activation-exponent-s8 | test | 0.0000 | no | 1.0000 | 0.00000 | 114 | 7.2 |
| B3-activation-exponent-s9 | test | 4.6562 | alarm | 0.9735 | 0.06983 | 113 | 7.3 |
| B4-activation-mantissa-s0 | test | 0.0000 | no | 1.0000 | 0.00000 | 122 | 6.5 |
| B4-activation-mantissa-s1 | test | 0.0000 | no | 1.0000 | 0.00000 | 113 | 7.0 |
| B4-activation-mantissa-s2 | test | 0.0000 | no | 1.0000 | 0.00000 | 90 | 6.6 |
| B4-activation-mantissa-s3 | test | 0.0000 | no | 1.0000 | 0.00000 | 113 | 7.0 |
| B4-activation-mantissa-s4 | test | 0.0000 | no | 1.0000 | 0.00000 | 109 | 7.0 |
| B4-activation-mantissa-s5 | test | 0.0000 | no | 1.0000 | 0.00000 | 109 | 7.0 |
| B4-activation-mantissa-s6 | test | 0.0000 | no | 1.0000 | 0.00000 | 113 | 7.0 |
| B4-activation-mantissa-s7 | test | 0.0000 | no | 1.0000 | 0.00000 | 109 | 6.4 |
| B4-activation-mantissa-s8 | test | 0.0000 | no | 1.0000 | 0.00000 | 114 | 7.2 |
| B4-activation-mantissa-s9 | test | 0.0000 | no | 1.0000 | 0.00000 | 113 | 7.0 |
| F1-fp16-eager | test | 24.2383 | alarm | 0.7312 | 1.83335 | 3200 | 103.2 |
| F2-bf16 | test | 0.2500 | alarm | 0.9865 | 0.00090 | 1404 | 86.2 |
| F3-no-template | test | 27.0054 | alarm | 0.6334 | 1.70901 | 3200 | 122.7 |
| F4-system-prompt | test | 3.6875 | alarm | 0.9167 | 0.04441 | 1440 | 84.8 |
| F5-no-mask | test | 23.3555 | alarm | 0.8193 | 0.34940 | 1378 | 78.6 |
| F6-rope-theta | test | 5.1797 | alarm | 0.8440 | 0.17855 | 1250 | 93.3 |
| F7-int8 | test | 0.3125 | alarm | 0.9871 | 0.00125 | 1393 | 88.5 |
| F8-int4 | test | 9.6094 | alarm | 0.7949 | 0.29733 | 1336 | 83.6 |
| F9-swap-layers | test | 9.8594 | alarm | 0.7455 | 0.45033 | 1230 | 81.9 |

Config SHA-256 `dacb99feab872808e88a56a07a488b0dfe09cb00bd58f0355f07201974803d5e`.

<!-- generated:end -->

## Every miss

- **All 10 B2 runs (weight mantissa bit flips).** Five never changed a long output, so they score 0, the same as R. The other five (seeds 0, 1, 2, 6 and 8) changed one or two tokens, and their largest token score is 0.0156. That equals the harmless H4-fp32 and H5-sdpa runs, so no threshold can separate them on this score.
- **6 of 10 B3 runs (activation exponent flips): seeds 0, 2, 3, 4, 6 and 8.** Seeds 0, 2, 4, 6 and 8 left every long output unchanged. Seed 3 scored 0.0312, exactly the threshold. The rule alarms only above the threshold, so it is a miss.
- **All 10 B4 runs (activation mantissa flips).** None changed a long output.

Reading identical tokens gives identical scores, so a fault that changes no long output cannot alarm. 20 of the 26 misses are of that kind. The pre-registration said so: the ceiling on this data was 29.

## Compared with the catch study's checks (exploratory)

| Check | Faults caught | False alarms |
| --- | --- | --- |
| Labels | 18 of 49 | 0 of 6 |
| First-token logprobs, 0.1 nats | 26 of 49 | 0 of 6 |
| Long output, exact | 29 of 49 | 3 of 6 |
| **Long output, read by the trusted model** | **23 of 49** | **0 of 6** |
| Intermediate hashes | 45 of 49 | 2 of 6 |

- Reading removed all three false alarms of the exact long-output comparison. It gave up 6 of its catches: the five B2 runs whose changes score like harmless rounding, and B3 seed 3.
- Every fault it caught, first-token logprobs also caught. Logprobs caught 3 more: B3 seeds 3, 4 and 8. On this data the long-answer check adds nothing over logprobs. Those come free with the short answers.
- The harmless differences were tiny. H4-fp32 and H5-sdpa each had one token, of about 1,390, that was 0.0156 (2⁻⁶) from the reader's top choice. That is the spacing of FP16 numbers between 16 and 32, so it is probably one rounding step in the logits; this is an interpretation, not measured. H2-batch1 changed a long output but scored 0: its changed token tied the reader's top choice exactly. The faults it caught scored from 0.25 (F2-bf16) to 40.7 (a weight exponent flip).
- Each run has about 1,400 scored tokens. DiFR's own guidance is that about 20,000 tokens give a stable score, so this is a small sample per run.

## Time

Reading one run's 100 long outputs took about 86 seconds on 4 CPU threads, one sequence at a time. That is about as long as generating them (108 seconds in the catch study). All 1,652 distinct sequences, shared across the 56 runs, took 1,626 seconds. These are CPU times, not GPU benchmarks.

## What this decides

`accept` keeps short answers: labels decide, with the honest-difference allowance. On a GPU the reader would have to be the trusted reference, so this check would add a trusted forward pass over every long output. It would add that cost and no catches over first-token logprobs, which also need a GPU reference with logprobs before they can decide anything.

## Data

- Per-sequence token scores: `evidence/long-answer-check/sequences.json`, keyed by the hash of request id and tokens.
- Per-run statistics, the threshold and the pass mark: `evidence/long-answer-check/summary.json`.
- The tables above are generated from them by `python3 scripts/long_answer_check.py report`; `tests/test_long_answer_check.py` checks they agree.
