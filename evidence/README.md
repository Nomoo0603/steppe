# Evidence

The saved records behind Steppe's claims. Files here are never regenerated in place: a new observation goes in a new folder. [docs/claims-and-evidence.md](../docs/claims-and-evidence.md) links each claim to the file that supports it. The folders are named for the stage of the project that produced them.

## Start here: the NVIDIA run, 30 November 2026

`milestone3/nvidia-reference/` holds one session on a rented NVIDIA RTX 2000 Ada. Everything in it is measured. It is preserved byte for byte, and `scripts/verify_nvidia_experiment.py` recomputes it.

| Path | What it is |
| --- | --- |
| `raw/reference/run-0.json` | The first run: FP16 weights with FP16 eager attention. 100 of 100 answers were `!!!!`, with no error. Rejected by the acceptance check. |
| `raw/attention-diagnostic.json` | The overflow diagnostic: an attention score of 262,995 against the FP16 maximum of 65,504, on synthetic input. |
| `raw/reference-stable-eager/` | Four runs through the direct handler after the FP32-score fix. Each matched the reference on 100 of 100. |
| `raw/durable-cli/` | Four more runs of the same configuration through the durable command-line runner, with the same result. |
| `raw/completed-replay/receipt.json` | A replay of a completed checkpoint: 100 results recovered, no new model calls. |
| `raw/cuda-export-verification.json`, `raw/artifact-verification.json` | The model files recreated on the GPU, matching all recorded hashes. |
| `raw/artifact-mismatch.json` | An earlier export whose model file did not match its recorded hash. It was not used. |
| `contract.json`, `compute-receipt.json` | The frozen contract (workload, model, runtime, acceptance rule) and the session's receipt, including its cost. |
| `control/` | Pod creation, the runtime correction, cleanup and the provider's billing observations. |
| `execution-history/` | The scripts and logs from the session. |

The reference these runs are compared with is the Apple M2 run in `milestone3/local-fp16.json`. It was measured locally with MLX and is not a GPU benchmark.

## Other folders

| Folder | What it holds | Label | Checked by |
| --- | --- | --- | --- |
| `closeout/` | The 30 November closeout: billing reconciliation to the prepaid balance, a check that no pods or volumes were left running, and `preservation.json`, a hash snapshot of the tree on that day. | Measured | Read by `scripts/build_proof_page.py` |
| `milestone3/` (outside `nvidia-reference/`) | Preparation before the GPU run: the local FP16 reference, conversion and CUDA image builds, an x86 compatibility check, packaging attempts that failed, and browser and unit-test logs. `SUMMARY.md` is a historical snapshot. | Measured locally; some steps failed and are recorded as failures | `scripts/verify_milestone3.py` |
| `milestone3/nvidia-validation/` | Unit, browser and repository-audit logs taken after the GPU run. | Measured | — |
| `milestone2/` | The earlier local language-model run (`llm-baseline/`), a controlled planning study and UI screenshots. `REPORT.md` describes it. | Measured locally; the planning study is synthetic | `scripts/verify_milestone2.py` |
| `local-baseline/` | A run of the small Naive Bayes classifier used as a stand-in model by the engine tests and the demo. | Fixture | — |
| `milestone4/` | A release freeze, a re-audit of the reference receipt, the billing check that followed, and scenario economics. | Measured; `economics.json` is scenario arithmetic | `scripts/audit_reference_release.py` |
| `milestone5/` | `audit-demo.json`: the sampling audit replayed on the saved outputs. `agreement-recorded-runs.md`: agreement across the recorded runs. `delivery/`: a `steppe deliver` run with the stand-in model. `grid-flex.json`: the grid simulation behind [/grid](https://www.steppe.works/grid). `site-economics.json`: scenario arithmetic. `llm-delivery-status.md` records that the language-model delivery has not been run with the real model. | Replayed; fixture; simulated; arithmetic | `scripts/audit_demo.py`, the unit tests |
| `accept/` | Receipts from `steppe accept`: a healthy run, a planted weight bit flip and the November FP16 setting, all with the real pinned model on a CPU, and the November GPU outputs replayed through the same code. [accept/README.md](accept/README.md) describes each. | Measured on CPU; the planted fault is synthetic; one file is replayed | `tests/test_accept.py` |
| `accept-2/` | The November GPU outputs replayed through `steppe accept` after the five review fixes (accept-2). [accept-2/README.md](accept-2/README.md). | Replayed; not a new measurement | `tests/test_accept.py` |
| `catch-study/` | The catch study of 29 December 2026: 56 pre-registered runs of the pinned model on a CPU, with faults injected on purpose. `raw/` holds every run's answers, first-token logprobs, long outputs and hidden-state hashes; `summary.json` the counts. Results: [docs/catch-study/results.md](../docs/catch-study/results.md). | Measured on CPU; the faults are synthetic. Not a GPU benchmark. | `tests/test_catch_study.py` |
| `long-answer-check/` | The long-answer check of 29 December 2026, a follow-up to the catch study: the trusted model's score for every token of every saved long output (`sequences.json`) and the per-run statistics, threshold and pass mark (`summary.json`). Results: [docs/catch-study/long-answer-results.md](../docs/catch-study/long-answer-results.md). It failed its pre-registered pass mark. | Measured on CPU; the faults are synthetic. Not a GPU benchmark. | `tests/test_long_answer_check.py` |
| `cheat-study/` | The cheat study of 29 December 2026: the pinned 1.5B model, the 0.5B substitute and three honest variants on 739 public Banking77 requests, with every answer's option logprobs and logits (`raw/`), the trusted model's Token-DiFR score for every distinct answer (`difr.json`), the registered analysis (`summary.json`) and the chart (`frontier.svg`). Results: [docs/cheat-study/results.md](../docs/cheat-study/results.md). Registered decision: NO-GO. | Measured on CPU; the cheats are synthetic. Not a GPU benchmark. | `tests/test_cheat_study.py` |
| `run-summary.json`, `tests.txt` | The earliest local engine run (6 items with the stand-in model) and its test log. | Fixture | — |

A match between two runs means the same outputs. It does not show which model or hardware ran, or that the answers are correct.
