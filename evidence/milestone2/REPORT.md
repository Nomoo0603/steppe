# STEPPE Milestone 2 — measured execution and controlled planning study

Local engineering release, 2026-11-29. Not commercial validation or a Mongolia GPU benchmark.

## Actual local language-model inference

| Metric | Measured result |
|---|---|
| Model | Qwen2.5-1.5B-Instruct, MLX 4-bit / group64 |
| Hardware | Apple M2, 8 GB unified memory |
| Dataset | Banking77 official test split, first 25 examples of four preselected intents; 100 total |
| Calibration | 12 separate training-split examples; 75% accuracy |
| Test accuracy | 91% (91 correct / 100 valid) |
| Invalid outputs | 0% |
| Workload end-to-end | 24.653372 seconds |
| Summed inference time | 24.335571 seconds |
| Model weight load | 0.772755 seconds after runtime imports; not full process cold start |
| Throughput | 4.056 input items / second |
| Tokens | 14,496 input / 200 generated (includes EOS) |
| Peak process RSS | 960,675,840 bytes (~961 MB decimal) |
| Checkpoint recovery | Interruption injected after 30 actual outputs; resumed; 0 accepted items reexecuted |
| Recovery reopen overhead | 0.000461 seconds; excludes inference/model reload because model stayed loaded |
| External charges | $0; no invoice-bearing provider used |
| Local economic cost | Electricity, depreciation and operator time unmeasured; not zero-cost compute |

Frozen acceptance: accuracy ≥65%, valid fraction ≥95%, 100% supplied input IDs reconciled, budget $0 external. Both conditions passed. Raw outputs and all per-item token/time/memory measurements are in llm-baseline/receipt.json. The separate browser runs repeated 91% accuracy. Do not pool timing across these runs into a statistical performance claim.

The 0.5B candidate failed train-split calibration; upgrading the model and clarifying the prompt used calibration data only. No local training or test-set prompt tuning occurred. Public test data may have appeared during model pretraining. This is four intent classes, not a77-class result or evidence of customer demand.

## Synthetic planner comparison

16 fixed factorial scenarios (2 hourly prices ×2 startup overheads ×2 deadlines ×2 slowdown factors), plus one injected interruption. Prices/timings/reliability are synthetic assumptions, not quotations or observed provider performance. All strategies share requirements within a scenario.

| Strategy | Successful deliveries | Budget violations | Total spend, including failures (synthetic USD) |
|---|---:|---:|---:|
| cheapest advertised | 9 / 17 | 0 | $0.057789 |
| cheapest estimated completion | 13 / 17 | 0 | $0.048909 |
| fastest eligible | 17 / 17 | 0 | $0.074139 |
| non adaptive | 16 / 17 | 0 | $0.063916 |
| single provider | 17 / 17 | 0 | $0.066693 |
| steppe | 17 / 17 | 0 | $0.063801 |

Totals including incomplete jobs must not be used to claim lower cost per successful delivery. Per-scenario cost per accepted output, completion time, deadline/quality attainment, lost work, recovery overhead and attempt/billing traces are saved in planning-experiments.json.

Observed counterexample to advertised hourly price: price800000-startup8-deadline120-slowdown1 has a slower provider at $0.80/hour and a reference at $1.60/hour. Cheapest advertised delivers40 outputs in36s for8,000 micro-USD; STEPPE delivers40 in4.5s for4,446 micro-USD. Per accepted output:200 versus111.15 micro-USD. Startup and throughput erase the cheaper hourly rate. These tiny amounts are scaled synthetic examples, not meaningful market quotes.

Adaptation example: price200000-startup0-deadline30-slowdown4. STEPPE completes40 in15.75s for4,223 micro-USD; non-adaptive completes40 in38s for3,891 micro-USD and misses the30s deadline. It spends less but fails the commercial requirement.

Limits and negative findings: fastest and optimal single-provider baselines also completed17/17. STEPPE and non-adaptive have identical completion/cost outcomes in13/17 scenarios. Adaptation is useful under some changed conditions, not universally necessary. The finite-family single-provider strategy should be retained when equally good. No novel algorithm or global optimum over arbitrary schedules is claimed. Synthetic wave barriers and independently billed per-attempt workers simplify real infrastructure.

## Validation and interface

- 28 Python tests pass, including all original14, 50 independent exhaustive-reference planner problems, qualification/billing/deadline/capacity, durable recovery, retry limits, stale/duplicate results and mocked external calls.
- 2 browser tests pass. The full real create/compare/approve/inference/receipt path, rejection/error states, cross-origin mutation protection, desktop/mobile layout and basic keyboard navigation were tested.
- Independent arithmetic/evidence checks reconcile LLM outputs/tokens/acceptance and all synthetic cost/attempt/uniqueness/summary totals.
- Screenshots: desktop-create.png, desktop-plan.png, desktop-receipt.png, desktop-experiments.png, mobile-receipt.png. Inspected actual renders; corrected screenshot scroll positioning and removed an empty stylesheet import.
- Vite package advisory fixed by upgrading to6.4.6; installation reported zero vulnerabilities.

## Remaining boundaries

Runpod async adapter is tested with mocked transport only and is disabled by default. No endpoint, credential, GPU job or paid usage exists. It reserves budget, preserves uncertain submission charges and avoids blind duplicate POSTs; no provider hard dollar cap is promised.

Portable Linux NVIDIA worker and onboarding package are prepared. Input/pinned-revision guards are tested. The pinned-base Linux ARM container built and passed offline imports, non-root UID and input/revision guard smoke tests. CUDA inference remains unverified; no NVIDIA execution is claimed. Linux FP16 and local MLX4-bit differ and must be aligned before a controlled economics benchmark. FIBO/Voyager remain unverified prospects, not providers with available capacity.

No GitHub remote connection, outreach, publishing, hosted database or paid service was created. The local repository contains reproducible code, pinned dependencies/data and test evidence.

Most valuable next engineering action: align inference precision, then validate the portable worker on an authorized NVIDIA reference before comparing economics. No credential or budget is required to continue local work.

## Fresh-checkout reproduction
Code at c2f36cc was cloned locally. All28 unit tests, independent evidence checks and the UI build passed. Reusing pinned installed runtime/model caches, another100-item offline LLM run completed with91% accuracy,0% invalid outputs,26.496741s workload time and968,278,016-byte peak RSS. This verifies code reproduction with cached dependencies, not an independent clean machine installation. Full artifacts are in fresh-checkout/.
