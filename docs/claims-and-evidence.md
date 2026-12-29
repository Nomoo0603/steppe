# Claims and evidence

Every public statement about Steppe should trace to a row in this table. Paths are relative to the repository root; `raw/`, `control/` and `execution-history/` are under `evidence/milestone3/nvidia-reference/`. Last checked 22 December 2026 by recomputing each number from the raw files.

**Status labels**
- **Measured**: observed on real hardware during an experiment.
- **Replayed**: saved real outputs, processed again by code written later.
- **Synthetic**: fault injection or a simulation with made-up inputs.
- **Fixture**: end-to-end run with the small regression classifier, not a language model.
- **Unit-tested**: exercised only with fake components.
- **Arithmetic**: follows from stated assumptions.
- **Secondary**: third-party reporting, not checked against primary data.
- **Not done**: proposed only.

## The NVIDIA experiment (30 November 2026)

| Claim | Status | Precise statement | Evidence |
| --- | --- | --- | --- |
| Workload | Measured | Qwen2.5-1.5B-Instruct as a dense FP16 derivative, dequantized from `mlx-community/Qwen2.5-1.5B-Instruct-4bit` at revision `8b403126`. 100 Banking77 test requests in 4 intents, 25 each, revision `57ec275d`. Fixed prompt, chat template SHA-256 `d5495a1e…`, greedy decoding, at most 4 new tokens, GPU batch size 8. | `data/shared-model-lock.json`, `evidence/milestone3/nvidia-reference/contract.json`, `data/banking77-evaluation.json` |
| Exact model recreation | Measured | On the rented GPU, Linux MLX with CUDA plus canonical serialization reproduced all 5 pinned file hashes of the FP16 derivative. A CPU export did not. This is the project's derivative; the upstream checkpoint is BF16. | `raw/artifact-verification.json`, `raw/cuda-export-verification.json`, `raw/artifact-mismatch.json` |
| Hardware | Measured | One NVIDIA RTX 2000 Ada (16 GB), driver 595.112.07, PyTorch 2.8.0+cu128, Transformers 4.57.1, rented from Runpod (EU region). | `raw/environment.json`, `raw/runtime-packages.txt` |
| Silent failure | Measured | The first run, with FP16 weights and Transformers eager attention in FP16, returned `!!!!` for 100 of 100 requests. No exception was raised. 0% valid, 0/100 agreement with the reference. | `raw/reference/run-0.json` |
| How it was caught | Measured | The run's pre-registered acceptance check in `worker/pod_benchmark.py` (≥95% valid, ≤5% disagreement with the reference, accuracy within 3 points) rejected it automatically. The harness stopped further repetitions and kept the outputs. The commit-then-audit protocol did not exist yet; it was written in December and rejects these outputs on replay. | `execution-history/steppe-operation.log`, `worker/pod_benchmark.py` lines 47–51, `raw/status.json` |
| Root cause | Measured (synthetic input) | Q·Kᵀ was computed in FP16 before scaling. A diagnostic on synthetic input, run on the same GPU, found unscaled scores up to 262,995, four times FP16's 65,504 maximum. Scaled, they would have been 23,246. | `raw/attention-diagnostic.json` |
| Novelty | Prior reports | The same class of failure is already reported for Qwen2-family eager attention in FP16: Transformers PR #33317 (2024) and issues #51079 and #52103 (2026). This incident is an independent reproduction caught by a reference check, not a new bug. | `docs/fp16-attention-incident.md#prior-reports` |
| Why every answer was `!!!!` | Inference | Consistent with non-finite logits under greedy decoding: argmax over NaN returns index 0, which is `!` in the Qwen2.5 vocabulary. Each failed output used all 4 new tokens (400 in total, against 200 in good runs). Not instrumented directly. | `raw/reference/run-0.json` token counts, Qwen2.5 `vocab.json` |
| Fix | Measured | A small patch computes attention scores in FP32. Weights, softmax output and values stay FP16, and the model bytes and acceptance thresholds did not change. Recorded as runtime contract version 2. The original rejected run is kept. | `worker/safe_attention.py`, `control/runtime-correction.json` |
| Eight corrected runs | Measured | 4 runs through the direct handler and 4 through the durable CLI, on the same GPU and configuration. All 8 produced identical predictions. They are repeats of one configuration, not 8 independent hardware samples. | `raw/reference-stable-eager/`, `raw/durable-cli/` |
| 100/100 agreement | Measured | Every corrected-run label equals the reference label for all 100 requests. | same, against `evidence/milestone3/local-fp16.json` |
| 91% accuracy | Measured | 91 of 100 labels match Banking77's own labels. The same 9 requests are wrong in all 8 GPU runs and in the reference. | same, against `data/banking77-evaluation.json` |
| Reference | Measured | An Apple M2 running MLX with the same FP16 derivative, batch size 1. It matched the local 4-bit model 100/100. It is a different runtime from the GPU run (Transformers, CUDA, batch 8). | `evidence/milestone3/local-fp16.json` |
| Checkpoint replay | Measured | A completed checkpoint was replayed: 100 results recovered, zero new model calls. No mid-batch crash was injected on the GPU. | `raw/completed-replay/receipt.json` |
| Speed | Measured, small sample | Warm wrapper time for 100 requests: median 2.206 s direct and 2.245 s through the durable CLI, 3 warm runs each. | `reports/STEPPE-NVIDIA-Reference-Results.md` |
| Cost | Measured | $0.1516 of reported usage: $0.1476 GPU and $0.0041 temporary disk. It reconciles to the prepaid balance change within $0.00000001 and includes setup and troubleshooting time. | `evidence/closeout/billing-reconciliation.json` |

**Accuracy and agreement are different measurements.** Accuracy compares the model's labels with the dataset's labels; it says how good the model is at the task. Agreement compares one run's labels with a reference run's labels; it says whether the infrastructure reproduced the reference. A run can agree 100% with a reference that is itself 91% accurate, as here. Agreement says nothing about whether those answers are right.

## What was built afterwards

| Claim | Status | Precise statement | Evidence |
| --- | --- | --- | --- |
| Commit-then-audit protocol | Unit-tested, replayed | Merkle commitment over every answer. A secret sealed before the run picks the sample after the commitment is fixed, and sampled answers are re-checked against a reference. On replay it accepts the corrected run and rejects the FP16 run. | `steppe/audit.py`, `tests/test_audit.py`, `evidence/milestone5/audit-demo.json` |
| Detection probability | Arithmetic | For *b* wrong answers among *n*, a uniform sample of *k* misses all of them with probability C(n−b, k)/C(n, k). Example: in a 1,000,000-answer batch, 919 samples catch a 0.5% error rate with 99% probability. This holds only if the reference is right for the sampled items and honest runs reproduce it exactly. | `steppe/audit.py`, `evidence/milestone5/audit-demo.json` |
| Allowance for honest differences | Arithmetic; the honest rate is borrowed | Honest machines may differ on up to 0.92% of answers, a rate borrowed from published measurements on two other models (arXiv 2611.15671) and not yet measured on Steppe's GPUs. The allowance is the smallest number of differing answers that rejects an honest supplier at most 1% of the time. 919 samples with 16 allowed reject an honest supplier 0.61% of the time and miss a 3.5% one 0.11% of the time, as stated, but cannot see a 0.5% error rate. At 100 answers, `accept` allows 4 and misses a 3.5% supplier 73% of the time, so its answers check is for gross faults. | `docs/honest-differences.md`, `data/honest-differences.json`, `steppe/audit.py` |
| Fault-injection cases | Synthetic | A provider that changes an answer after committing, or answers some requests without running the model. Measured detection rates match the formula. | `scripts/audit_demo.py` |
| Honest disagreement bound | Arithmetic | 0 disagreements in 100 unique requests bounds the true disagreement rate at about 2.95% (95% one-sided). That is too loose to set tight allowances. | `evidence/milestone5/audit-demo.json` |
| `steppe check` | Unit-tested, replayed | Sends a frozen workload to an OpenAI-compatible endpoint at temperature 0 and compares every answer with a reference. It is demonstrated offline by replaying the two saved NVIDIA runs. **No network provider has been checked.** When one person runs the check and holds the full reference, the sampled audit adds nothing beyond the full comparison; it matters when an operator produces the answers. | `steppe/check.py`, `tests/test_check.py` |
| `steppe deliver` | Fixture | An end-to-end run of plan, execute, pause on a simulated grid signal, restart, resume, commit, buyer re-execution audit and report. The executor is the Naive Bayes regression classifier (73% on the 100 requests), not a language model. | `steppe/delivery.py`, `evidence/milestone5/delivery/` |
| `steppe deliver --llm` | Unit-tested | The same flow through the language-model engine. It has been tested with a fake model only, and has not run with the real model. | `tests/test_grid_delivery.py`, `evidence/milestone5/llm-delivery-status.md` |
| Grid-aware scheduling | Synthetic | A year-long simulation with a synthetic workload and rule-based peak windows (November–February, 17:00–22:00). At 70% utilization every 24-hour job finished on time. Real dispatch data was not used. | `steppe/gridflex.py`, `evidence/milestone5/grid-flex.json` |
| Power share of GPU-hour cost | Arithmetic | 1.6–16% across 36 scenarios of assumed hardware price, power draw, lifetime and power price. These are assumptions, not quotes or meter readings. | `scripts/site_economics.py` |
| Which checks catch which faults | Measured on CPU, synthetic faults | 56 pre-registered runs of the pinned model on a CPU, with faults injected on purpose. Labels caught 18 of 49 faults with 0 false alarms on 6 harmless differences; first-token logprobs at 0.1 nats 26 of 49, also with 0; long output 29 of 49 with 3 false alarms; hidden-state hashes 45 of 49 with 2. Not a GPU benchmark and not a field failure rate. | `docs/catch-study/results.md`, `evidence/catch-study/` |
| The FP16 failure follows the setting, not the GPU | Measured on CPU, exploratory | FP16 eager attention without the FP32-score fix answered `!!!!` to 100 of 100 requests on a CPU, as it did on the NVIDIA GPU. With the fix, the CPU's labels and raw answers match the November NVIDIA run on 100 of 100. | `evidence/catch-study/raw/F1-fp16-eager.json`, `evidence/catch-study/raw/R.json` |
| Model rebuilt on any CPU | Measured on CPU | `scripts/rebuild_pinned_model.py` rebuilt the FP16 derivative from the pinned 4-bit source with numpy and reproduced all 5 pinned file hashes, in 34 s on a 4-core x86 CPU. It rounds each weight once from an exact product; the earlier MLX CPU export did not match. | `scripts/rebuild_pinned_model.py`, `tests/test_rebuild_pinned_model.py` |
| `steppe accept` | Measured on CPU, replayed, unit-tested | One command on a rented machine gives KEEP, RETURN or CAN'T TELL from four checks: it computes, it is the exact advertised GPU variant, it runs at the expected speed (or speed is stated as not judged where Steppe has no measured speed), and at most 4 of 100 labels differ from the reference, an allowance for honest differences. A partial run never gives KEEP. `accept-verify` recomputes the verdict and every check from the receipt, fails on any mismatch, and lists what is only claimed, such as the hardware itself; software alone cannot prove hardware. These fixes (accept-2), five from a review and one found while fixing, are unit-tested; the earlier CPU runs were recorded with accept-1 and still pass the re-check, and one healthy CPU run was recorded with accept-2. Wrong answers are rerun under the safe runtime to tell a software setting from a machine fault. On a 4-core CPU with the real pinned model: a healthy run gave KEEP in 100 s, a planted weight bit flip gave RETURN in 201 s, and the November FP16 setting gave KEEP with the setting named, in 190 s. The recorded November GPU outputs, replayed, are put down to the setting. It has not run on any GPU. | `docs/accept/design.md`, `evidence/accept/`, `evidence/accept-2/`, `tests/test_accept.py` |
| Long-answer check | Measured on CPU with injected faults; failed its pre-registered pass mark | The trusted model read every saved catch-study long output and scored each token's distance from its own top choice (the greedy margin of Token-DiFR, arXiv 2511.20621). It caught 23 of 49 faults, with no false alarm on 6 harmless changes and both compressed models caught; the pass mark needed more than 26. Every fault it caught, first-token logprobs also caught. A follow-up to the catch study, whose runs had been seen. | `docs/catch-study/long-answer-results.md`, `evidence/long-answer-check/`, `tests/test_long_answer_check.py` |
| 3,080-request set | Not done | 3,080 Banking77 test requests in 77 intents, hashed and licensed CC-BY-4.0. The prompt is not calibrated and the set has never been run. | `data/expanded-workload-lock.json` |

## Mongolia

All figures are secondary reporting found through search results and checked on 4 and 22 December 2026. Read the original before quoting any of them. Details, periods and links: [docs/mongolia.md](mongolia.md) and `data/mongolia-grid-facts.json`. The earlier fact check is in `docs/history/mongolia-fact-check-2026-12-04.md`.

| Claim | Status |
| --- | --- |
| On 25 August 2026, ten memoranda were signed for a proposed package of about 863 MW of data-centre and related infrastructure, under the ministry of digital development's green AI data-centre initiative | Reported. Memoranda are not built, financed or contracted capacity, and the sources found do not state their legal status. |
| Installed capacity of 1,836 MW (stated September 2026) | Reported. The 150 MW of batteries is part of a separate planned winter supply figure (1,595 MW) and is not described as included in 1,836 MW. Other totals exist (1,808 MW at the end of 2025, 1,936 MW from the regulator), so always state the date and source. |
| A peak load of 1,803 MW on 19 January 2026, with little or no reserve | Reported observation, from the energy regulator and news reports. |
| A peak of 1,956 MW expected in winter 2026–27 | Projection, attributed to experts cited by the energy minister. Not an observation. |
| About 21.4% of 2025 electricity consumption was imported | Reported by the energy regulator. |
| Mongolian power is cheaper for data centres | Not claimed. Steppe has no verified tariff, and the cost arithmetic in `scripts/site_economics.py` is scenario arithmetic only. |
| Any Mongolian operator, grid body or customer has taken part | No. <!-- site:omit --> |

## What output agreement does not establish

- **Which model ran.** Two different models can give the same label. Use model-equality tests or activation checks (for example TOPLOC) for identity.
- **Which hardware ran.** Nothing here attests to the device.
- **Task correctness.** Agreement with a wrong reference is still wrong; see accuracy above.
- **Misconduct.** A disagreement can come from precision, kernels, batching, chat templates or quantization. It is not evidence of bad faith.
- **Long-form outputs.** Short labels hide small numerical differences. Logprobs or long greedy generations are more sensitive.
