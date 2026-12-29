# Checking long answers by reading them: pre-registration

**Status: pre-registered on 29 December 2026, before any score was computed.** This is a follow-up to the [catch study](results.md). Its 56 runs, and which of them changed their long outputs, were already seen, so this is not a blind test of new data. It runs on a CPU, on outputs from faults injected on purpose. It is not a GPU benchmark.

The machine-readable version is [data/long-answer-check.json](../../data/long-answer-check.json). Its SHA-256, over the canonical JSON (sorted keys, no spaces), is:

`dacb99feab872808e88a56a07a488b0dfe09cb00bd58f0355f07201974803d5e`

`scripts/long_answer_check.py` refuses to run if the config no longer matches this hash.

## Question

The catch study compared long outputs exactly (C3). It caught 29 of 49 faults but also alarmed on 3 of 6 harmless differences, because harmless arithmetic changes sometimes flip a near-tie between two tokens. Can a trusted model read the supplier's long output and tell a near-tie from a real fault?

## Method, credited

The method is Token-DiFR (Karvonen, Reuter, Rinberg, Marks, Garriga-Alonso and Warr, 2025, arXiv 2511.20621). Its public code, [token-difr](https://github.com/adamkarvonen/token-difr), is MIT-licensed. For greedy decoding, its token margin is the reference model's top logit minus its logit for the token the supplier produced. That is 0 when they agree and grows the further the supplied token is from the reference's choice. Steppe's version is a small reimplementation for the pinned model, because token-difr targets vLLM and hosted APIs.

- **Reader:** the pinned FP16 model, on a CPU, with Steppe's safe runtime (eager attention with FP32 scores), 4 threads, one sequence at a time with no padding.
- **Input:** the catch study's long prompt in the pinned chat template, exactly as R used it, followed by the supplier's saved output tokens, up to and including the first end token.
- **Token score:** the reader's largest logit minus its logit for the supplied token, from one forward pass, in FP32.
- **Run statistic:** the largest token score in the run, over every token of every request.
- **Also reported, not used to decide:** the exact-match rate over tokens and the mean token score.

## Threshold, chosen on some runs and tested on others

- **Calibration runs:** R read back by the reader, H1-repeat, H3-threads1 and H5-sdpa. The harmless runs alternate in their pre-registered order.
- **Threshold:** twice the largest run statistic among the calibration runs.
- **Test runs:** H2-batch1, H4-fp32 and H6-nocache, and all 49 faults.
- **Alarm:** a run statistic above the threshold.

## Pass mark

All three must hold:

1. No alarm on any of the 6 harmless differences.
2. Both compressed models, F7-int8 and F8-int4, alarm.
3. More than 26 of the 49 faults alarm. First-token logprobs at 0.1 nats caught 26.

If it fails, it is reported as failed, and `steppe accept` stays with short answers. The statistic, threshold rule and pass mark are not changed after the scores are seen. Every miss and the time taken are reported.

## Known before scoring

- Reading the same tokens gives the same scores. A fault whose long outputs all equal R's cannot alarm. The catch study found changed long outputs in 29 of the 49 fault runs, so 29 is the most this check can catch here.
- H2-batch1, H4-fp32 and H5-sdpa each changed 1 or 2 long outputs. H5-sdpa is in the calibration set; H2-batch1 and H4-fp32 are tested.

Output agreement is not model identity, hardware authenticity or correctness.
