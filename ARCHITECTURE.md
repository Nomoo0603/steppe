# Architecture

Steppe is a Python 3.10 package that uses only the standard library, plus a pinned CUDA worker. One path matters: freeze a workload, run it, compare the answers with a trusted reference, and accept or reject. Everything else in the repository is supporting evidence or earlier exploration, listed separately below.

Each part is labelled the way [docs/claims-and-evidence.md](docs/claims-and-evidence.md) labels claims: measured, replayed, unit-tested or simulated.

## The check

| File | What it does | Status |
| --- | --- | --- |
| [steppe/check.py](steppe/check.py) | `python3 -m steppe check`. Sends the frozen Banking77 workload to an OpenAI-compatible endpoint (presets or `custom`), or replays a saved run, and compares every answer with a reference. Reports validity, agreement and accuracy separately. `leaderboard` tabulates saved reports. Network providers are paid: it refuses to send without `--yes` and reads the key from `STEPPE_API_KEY`. | Unit-tested; replayed on the November runs |
| [steppe/audit.py](steppe/audit.py) | Commit-then-audit. Merkle root over every answer, a secret sealed before the run, sample selection after the commitment, inclusion proofs and the detection probability C(n−b, k)/C(n, k). The allowance for honest differences, chosen from the rate in [data/honest-differences.json](data/honest-differences.json), with both of its errors ([docs/honest-differences.md](docs/honest-differences.md)). | Unit-tested; replayed by [scripts/audit_demo.py](scripts/audit_demo.py) |
| [steppe/accept.py](steppe/accept.py), [steppe/accept_runtime.py](steppe/accept_runtime.py) | `python3 -m steppe accept` and `accept-verify`. Runs the pinned model on a machine just rented and says KEEP, RETURN or CAN'T TELL from four checks, with a receipt whose verdict and checks anyone can recompute. See [docs/accept/design.md](docs/accept/design.md). | Measured on CPU; unit-tested; not yet run on a GPU |
| [steppe/study.py](steppe/study.py) | `python3 -m steppe agreement`. Agreement, accuracy and repeat stability across several runs of one frozen workload. `--json` saves the full result. | Unit-tested |
| [scripts/study_plan.py](scripts/study_plan.py), [data/study-plan.json](data/study-plan.json) | The planned multi-GPU, multi-provider study: its budget, computed from hours, rates and token counts, and the results page, which fills only from `steppe agreement --json` output and is written outside `site/`. | Unit-tested; nothing has run |
| [scripts/reproducibility_report.py](scripts/reproducibility_report.py) | Writes a Markdown reproducibility report from saved runs. | Unit-tested |

The website runs a JavaScript copy of the Merkle and sampling code in `steppe/audit.py`, and checks it against vectors from the Python on every load. See [docs/website.md](docs/website.md).

## The worker and the reference

| File | What it does | Status |
| --- | --- | --- |
| [worker/](worker/) | The Linux NVIDIA worker that ran on the rented GPU on 30 November 2026. `handler.py` is the allowlisted runtime (no shell, no model URLs, no submitted code). `safe_attention.py` computes attention scores in FP32 with FP16 weights, the fix for the overflow. `materialize_shared.py` and `canonical_artifact.py` recreate the pinned model files and stop on any hash mismatch. `pod_benchmark.py` runs the workload and applies the acceptance check fixed in advance. `batch_cli.py` checkpoints each item. | Measured on one GPU; frozen byte for byte |
| [steppe/llm.py](steppe/llm.py) | The pinned MLX adapter that produced the Apple M2 reference, with weights verified before use. | Measured locally on Apple silicon (not a GPU benchmark) |
| [data/shared-model-lock.json](data/shared-model-lock.json) | Hashes of every model and tokenizer file both machines used. | Frozen |
| [pilot/](pilot/) | The operator kit: `preflight.py` checks the machine offline, `run.py` runs the frozen workload within stated bounds, `verify.py` reconciles the exported results offline. Guide in [docs/pilot/](docs/pilot/). | Unit-tested with mocked runs |

## Evidence and verification

The evidence folders are indexed in [evidence/README.md](evidence/README.md). These scripts recompute the claims from saved files, with no model, network or credentials:

- `scripts/verify_nvidia_experiment.py`: the accepted and rejected NVIDIA runs and their receipts.
- `scripts/verify_milestone3.py`: the local FP16 reference, the shared model manifest, the dataset hashes and the NVIDIA outputs, checkpoints and cleanup.
- `scripts/verify_milestone2.py`: the earlier local language-model run, its token accounting and its cost arithmetic.
- `scripts/audit_demo.py`: the sampling audit on the saved outputs.
- `scripts/audit_repository.py`: a secret and large-file scan of the tracked tree and its history.

## The engine

| File | What it does | Status |
| --- | --- | --- |
| [steppe/engine.py](steppe/engine.py) | SQLite (WAL) contracts, leases, bounded attempts, idempotent ingestion, checkpoints and receipts. Receipts carry a Merkle commitment in the `audit.py` format. `python3 -m steppe demo` and `verify` use it. | Unit-tested |
| [steppe/planner.py](steppe/planner.py) | The only constrained optimizer. Enumerates a bounded family of chunk sizes and provider allocations in integer micro-USD, including peak windows and resume costs. | Unit-tested; brute-force checked on small problems |
| [steppe/delivery.py](steppe/delivery.py) | `python3 -m steppe deliver`. Plan, execute, pause, restart, resume, commit and audit, end to end. The executor is a small pinned regression classifier, a stand-in for a language model. | Runs end to end with a stand-in model |
| [steppe/gridflex.py](steppe/gridflex.py), [scripts/grid_flex_study.py](scripts/grid_flex_study.py) | Pausing batch work during grid peak windows. Timing comes from `planner.advance`, so there is no second scheduler. Drives the [/grid](https://www.steppe.works/grid) page. | Simulated, synthetic workload |

## The website

`scripts/build_proof_page.py` builds `site/index.html` and `site/grid.html` from `scripts/templates/` and the saved evidence. `scripts/build_site_preview.js` draws the link preview and checks both pages in a browser. Details in [docs/website.md](docs/website.md).

## Earlier exploration

These parts are kept and tested but are not on the path above. They come from the period before the November run, when Steppe was planned as a scheduler across compute providers.

- `steppe/experiments.py`: synthetic provider experiments on virtual clocks.
- `steppe/runpod.py`, `steppe/pilot.py`, `steppe/pod_guard.py`: the Runpod adapter and the bounded lifecycle that prepared the November run. Disabled without a separately approved permit.
- `steppe/server.py`, `steppe/appjob.py`, `ui/`: a loopback-only local app with a React interface.
- `scripts/site_economics.py`, `scripts/pilot_economics.py`: scenario arithmetic, not measurements.
- `scripts/package_*.py`, `scripts/prepare_*.py`, `scripts/lock_shared_model.py`, `scripts/local_precision_check.py`, `scripts/verify_pod_reference.py`, `scripts/audit_reference_release.py`: preparation for the November run.
- [docs/milestone3/](docs/milestone3/): the November runbooks. [docs/history/](docs/history/): superseded documents.

## Boundaries

- Network access is limited to three places: `scripts/prepare_*.py` downloads pinned public assets; `steppe check` calls a network provider only with `--yes`; and the Runpod code needs a separately approved permit.
- The worker runs an allowlisted runtime. No part of Steppe executes submitted commands.
- A match between answers shows the same outputs. It does not show which model or hardware ran, or that the answers are correct.
