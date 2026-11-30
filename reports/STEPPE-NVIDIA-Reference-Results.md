# STEPPE — NVIDIA reference validation

Private engineering report. Not published or sent. Measurements: 2026-11-30 UTC.
This addendum preserves the original International Reference Baseline and FIBO proposal PDFs.

STEPPE recreated its original dense FP16 derivative byte for byte on one authorized Runpod NVIDIA Pod, executed the frozen workload, validated every result, replayed completed checkpoints without model calls, exported the evidence and terminated the Pod. This is independent NVIDIA engineering validation. Mongolia's competitiveness and customer demand remain unmeasured.

## Actual experiment

One NVIDIA RTX 2000 Ada Generation, Secure Cloud EU-RO-1, 16,724,066,304 CUDA-visible bytes, 31GB provider-allocated host RAM, six vCPUs. Python3.12.3, PyTorch2.8.0+cu128, Transformers4.57.1, CUDA runtime12.8, driver595.112.07. The immutable prebuilt image is recorded in the receipt. No large local image build or model export occurred; only a 32KB synthetic serialization probe ran on the Mac.

The model is the exact dequantized derivative of `mlx-community/Qwen2.5-1.5B-Instruct-4bit`, revision `8b403126fc14f14cfc99bb4cfa72ecbc129ea677`, artifact `3a80dae01d55431f77ac9b89268af15969d644be95533f2401edb49b679429b0`. All five original artifact file hashes matched. This derivative retains information lost during the original quantization; it is not a replacement upstream full-precision checkpoint.

Banking77 is pinned to `PolyAI-LDN/task-specific-datasets` revision `57ec275d8078af65b7731c2a98be812d844a6d6b`. The original 100-example test subset contains four predetermined intents, 25 examples each. Prompt, IDs, labels, tokenization, greedy decoding, four-token limit, batch8 and quality thresholds were frozen. Calibration used separate training examples. Public test data may have appeared in pretraining.

## Results

| Method | Process-cold wrapper | Warm wrappers, n=3 | Warm median | Accuracy / valid |
| --- | ---: | --- | ---: | --- |
| Direct Transformers handler | 8.477373s | 2.208134, 2.205433, 2.205967s | 2.205967s | 91% / 100% each run |
| Existing STEPPE durable operator CLI | 8.540648s | 2.244600, 2.245529, 2.232417s | 2.244600s | 91% / 100% each run |

Both methods used the same device, model, runtime and internal batch8. The CLI persisted results in SQLite after groups of32. Median warm wrapper overhead was1.7513%; STEPPE did not outperform the direct runtime on throughput. Warm samples are few and method order was fixed. No statistical significance, production SLA or scheduler advantage is established.

All eight accepted runs reconciled100 IDs,14,496 input tokens and200 output tokens, with zero prediction disagreements versus the saved local FP16 control. There were800 accepted benchmark outputs over100 unique examples;91 correct and nine wrong labels per repetition. Acceptance means the explicit quality/completeness contract passed, not that every classification was correct.

The local FP16 control took38.100570s for100 inputs using MLX batch1. GPU Transformers uses batch8 and a different runtime. These are configuration-specific observations, not an isolated hardware speedup experiment. Cold wrapper time includes integrity checks/import/model initialization; it excludes Pod allocation, dependency setup, downloads and export. Stage logs contain retries and a re-verification timer; they must not be interpreted as a complete setup-time breakdown.

Completed-checkpoint replay resumed100 existing results, made zero new model calls and retained100 unique IDs. This demonstrates idempotent completed-work replay. Remote partial-crash recovery was not injected; earlier synthetic lease/retry tests and actual local interruption evidence remain separate.

## Failures and explicit correction

The original Linux MLX CPU export failed the original file hashes. A serialization probe established different macOS/libc++ versus Linux/libstdc++ tensor payload order. CPU values still differed after restoring that order. Linux MLX CUDA conversion plus the recorded original payload order reproduced the complete original weight-file SHA-256 `878197816192b6a89ae3179bfeaa8ed66be0bd52afeb60f8a9dfd92c07080cca`. The manifest and model were not replaced.

The first real GPU run with native eager FP16 attention returned100 invalid outputs and was rejected. Synthetic diagnostics found finite Q/K projections but unscaled attention scores exceeding FP16's65504 finite range. Runtime v2 computes QK attention scores in FP32 before softmax; weights, projections, probabilities and values retain FP16. The pinned source chat template is now explicitly hash-bound. No task/prompt/threshold tuning was performed. Both corrected methods passed. The runtime change is recorded in a new contract; the original failure is retained and excluded from accepted measurements.

Runpod REST exec and log streaming returned403 with the restricted credential. Dedicated SSH was used after validating the host fingerprint against authenticated existing container logs. API credentials and repository credentials never entered the worker. A proposed web-terminal enablement was rejected by automatic approval review and was not performed.

## Economics and cleanup

User authorization was$5 total and$0.60/hour maximum compute. The actual quote was$0.24/hour, with50GB ephemeral container disk and no persistent volume. Allocation creation was02:23:20.441 UTC; absence was verified by03:00:15.264 UTC. This interval upper-estimates allocation duration at2214.823s. Compute estimate:$0.147655; disk estimate about$0.004272 using$5 per30-day month. These are estimates, not invoices. Setup, troubleshooting, failed exports and idle allocation are part of experiment economics.

Observed account-credit reduction was$0.1516159926 from a separately user-funded$10 balance. It is an account-wide measurement, not an attributable Pod invoice. Itemized billing records were empty at the latest check and the console states billing is one hour behind. Actual attributable cost and billed duration remain null; there is no claim of a$0 charge or settled commercial acceptance. No future resources are scheduled.

The dedicated Pod was deleted; subsequent GET returned404 and the full Pod list was empty. The console showed$0.000/hour spend and auto-pay disabled. The Storage page showed its new-volume introduction. The restricted API denied volume listing; no permission was expanded. No persistent storage or deferred deployment was requested. Client-side cleanup controls cannot guarantee every external billing outcome.

## Inspect and reproduce

From the repository root, without a model or provider key:

```sh
python3 scripts/verify_nvidia_experiment.py
python3 scripts/verify_milestone3.py
python3 -m unittest discover -s tests -v
```

See `evidence/milestone3/nvidia-reference/compute-receipt.json`, its hashed contract, raw accepted/rejected outputs, package snapshots, environment evidence and control records. `execution-history/` preserves the actual remote scripts and logs. Small SQLite files and original archive remain in ignored local artifacts; no weights or credentials are committed. Hashes establish artifact integrity, not independent proof of correct remote computation.

The consolidated remote recipe is `docs/milestone3/NVIDIA-RUNBOOK.md`. Its refactored materializer combines the successful live steps and has lightweight unit coverage; a second fresh-Pod execution has not been purchased. The older Serverless route and three-method queue comparison remain deferred.

## Commercial assessment

The strongest demonstrated capability is exact cross-platform model portability with deterministic acceptance, a measurable durable execution wrapper and inspectable evidence. The direct runtime is faster here. The central optimizer has only the existing explicitly synthetic baseline comparisons; this Pod experiment provides no new optimizer superiority result.

A small100-example, four-class workload cannot establish viable delivery margins, industrial electricity demand or a Mongolia cost advantage. One-off startup and operator effort dwarf useful inference for this sample. A pilot must establish a real buyer's delay-tolerant workload, relevant quality evaluation, sustained utilization, supplier rights/price and support responsibility. No customers, invoices, partnerships or Mongolian measurements have been fabricated. FIBO is an unverified prospective infrastructure participant; the private pilot addendum lists the concrete access and commercial gates.

## Final validation record

56 unit/adversarial tests passed. All offline evidence verifiers passed. A fresh local clone of2c497f4 passed those tests/verifiers and packaged the small worker without credentials, models or network. UI production build passed; one read-only browser test passed and desktop/mobile screenshots were visually inspected. Historical full-inference browser results remain preserved. Latest itemized billing recheck at03:20:12 UTC returned no records. Logs are in `evidence/milestone3/nvidia-validation/`; fresh-checkout verification does not imply a second fresh GPU reproduction.
