# FIBO engineering appendix - operator-controlled pilot

Prepared 30 November 2026. Private draft, not sent. This package needs no private repository access. No FIBO execution, price agreement or deployment has occurred. The engineer retains control of installation, networking, execution and cleanup.

## 1. Scope and trust boundary

Use an isolated non-production Linux x86-64 host and a dedicated non-root account. No STEPPE account, cloud token, root SSH delegation, inbound port, daemon, production network connection or customer data is needed. Review the small Python source before running it. A provider engineer runs the commands. STEPPE receives only an explicitly approved small evidence export. Do not mount home directories, secrets or production storage into a container. Provider isolation/firewall controls remain the engineer's responsibility; a Python environment is not a security boundary.

Before scheduling, agree named operator, legal entity/location, compatible GPU, allocated RAM, start/end window, price and minimum billable period or a sponsored-slot statement, all storage/transfer/installation charges, supplier permissions, evidence disclosure and deletion procedure. The authorization template is deliberately false with unknown price. This document is not permission to execute. No new spending is approved by STEPPE's owner.

## 2. Requirements and compatibility gate

The measured reference is one NVIDIA RTX 2000 Ada,16 GB advertised VRAM,31 GB allocated host RAM, PyTorch 2.8.0+cu128, Transformers 4.57.1, CUDA runtime 12.8, Linux x86-64/Python 3.12.3. Preparation needs >=24 GB allocated RAM and >=12 GiB available RAM/free disk;50 GB disposable workspace was sufficient. No large build/model export belongs on the 8 GB Mac.

Use an existing compatible environment or an operator-approved prebuilt runtime. Measured image: `runpod/pytorch@sha256:4d1721e62b56d345c83b4fd6090664be6daf9312caab5b2e76f23d8231941851`. It is a reference, not an instruction to give STEPPE Docker administrator access. Existing provider SLURM/rootless-container isolation is acceptable. Select one authorized device with CUDA_VISIBLE_DEVICES.

Do not assume an advertised B300 supports the frozen software stack. The preflight checks exact primary package versions, actual CUDA availability, artifact hashes and a tiny finite-math kernel. A different GPU/driver or failing kernel is a real compatibility result. Stop; a common-runtime revision and both-environment requalification need separate approval. Do not silently upgrade the stack, change the model or present a new configuration as matched reference.

## 3. Inspect and prepare

Compare the archive SHA-256 with the separate review manifest, inspect member names, extract into a NEW engineer-owned staging directory and inspect MANIFEST.json and source. No installer runs automatically. Manifest hashes are integrity checks, not signatures or trust guarantees. Obtain the package directly from the approved owner, not an unsolicited link.

The primary dependencies are pinned; complete reference package snapshots are supplied for inspection. This is not a hermetic, signed supply-chain build. Stage binary packages/public model files on an approved download host if production outbound access is prohibited. Setup may need official PyPI/CDN and pinned public Hugging Face files. Inference uses local files only, trust_remote_code=False and no network API. Enforce outbound denial with the provider firewall or approved container network policy after preparation; environment offline flags alone are not a firewall.

From the extracted directory, on authorized Linux only:

```sh
python3 -m venv .convert
.convert/bin/python -m pip install --no-cache-dir --only-binary=:all: -r worker/requirements-convert.txt
timeout 900s env STEPPE_REMOTE_PREPARE=1 .convert/bin/python worker/materialize_shared.py --root "$PWD/assets"
python3 -m venv --system-site-packages .runtime
.runtime/bin/python -m pip install --no-cache-dir --only-binary=:all: -r worker/requirements-pod.txt
```

The base Python environment must already contain the approved Torch 2.8.0+cu128 runtime. Conversion uses a separate pinned Linux MLX CUDA environment. CPU export was rejected in the reference. The streaming canonicalizer only restores tensor payload ordering and accepts the result only if the COMPLETE original SHA-256 matches. All five original files must match. Stop on any mismatch. These consolidated scripts are offline-tested and derived from successful reference steps; they have not yet run on a partner host.

## 4. Bounded execution and acceptance

Copy pilot/authorization.example.json to a private operator file. Record actual written approval, a 30-900second execution limit, known all-in hourly rate and sufficient execution budget (including 10 seconds termination reserve), or confirmed sponsored access. Separately cap setup/allocation at an agreed total window, proposed 45 minutes. Unknown price blocks execution. The operator must attend and enforce provider-side limits where supported; the supervisor cannot end host billing.

```sh
mkdir preflight-output
.runtime/bin/python pilot/preflight.py --model "$PWD/assets/steppe-fp16" --out "$PWD/preflight-output" > preflight-review.json
.runtime/bin/python pilot/run.py --authorization "$PWD/operator-approval.json" --model "$PWD/assets/steppe-fp16" --out "$PWD/results-new"
python3 pilot/verify.py "$PWD/results-new" > verified-delivery.json
```

Review preflight before the second command. The supervisor repeats preflight, then calls the EXISTING direct benchmark and SQLite CLI, one cold plus three warm repetitions each, and completed-checkpoint replay. It uses one child phase at a time, a sanitized environment, fixed commands and a fresh output directory. Failure/timeout stops later phases; only its own process group is terminated. There are no automatic retries or external calls. The supervisor has mocked timeout tests, not a new live partner validation.

Frozen workload:100 unique public Banking77 inputs, four intents, Qwen2.5-1.5B derivative revision 8b403126fc14f14cfc99bb4cfa72ecbc129ea677, artifact 3a80dae01d55431f77ac9b89268af15969d644be95533f2401edb49b679429b0. Prompt/dataset/hash/settings are in data/shared-model-lock.json and data/llm-lock.json. Batch 8, greedy max 4 tokens, FP16 weights with explicit eager FP32 attention scores. Original native FP16 eager failure is preserved in the reference; it is not hidden by the correction.

Acceptance: all IDs exactly once per repetition, complete format/token reconciliation, accuracy>=65%, valid outputs>=95%, accuracy within 3 percentage points and prediction disagreement<=5% versus local control. These are ENGINEERING reference thresholds, not a production accuracy promise. Eight repetitions are 800 outputs over 100 unique inputs. Completed replay must resume 100 with zero model calls; partial-crash recovery is not thereby proven.

## 5. Evidence export and cleanup

Review JSON/logs locally. Export reference/, durable-cli/ and completed-replay/ receipt JSON, preflight.json, session.json, export-manifest.json, approved environment/billing/timing metadata and verified-delivery.json. Checkpoints can remain on the operator host for review. Do not export model weights, environments, approval references, hostnames, IPs, SSH keys, account IDs, unrestricted logs or customer data. Review all logs before sharing; no automatic upload exists.

Record separately supplier location/allocation, setup and transfer timestamps/bytes, operator minutes, actual invoice/usage components and any failures. Unknown charges remain null. Counts, quality and receipt hashes can be verified without loading a model. Hashes are not remote attestation.

Stop the owned worker/job and confirm no child process or scheduler reservation remains. Revoke any temporary access through the provider's own controls; operator-run execution needs no STEPPE SSH access. End the agreed allocation and check final usage/storage. Do NOT terminate an existing FIBO machine or delete other workloads. After approved evidence retention, the operator removes only the explicitly agreed staging/model/output directory. No script recursively deletes host data. Proposed retention:30 days for approved public-data evidence, subject to agreement; never auto-delete evidence before review. External attribution/publication requires separate permission.

Licenses: model derivative Apache-2.0; Banking77 CC-BY-4.0 with source/revision attribution in data/llm-lock.json and THIRD_PARTY_NOTICES.md. Legal/resale/data-transfer gates are in LEGAL-AND-PERMISSIONS.md; workload success does not establish those permissions.
