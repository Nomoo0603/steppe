# Proven NVIDIA route and reproduction boundary

Current result: see `reports/STEPPE-NVIDIA-Reference-Results.md` and the offline verifier. The single authorized Runpod attempt is finished and its Pod deleted. There is no authorization for another paid Pod or FIBO execution. The original setup document is a preparation snapshot; this document supersedes its CPU converter, proposed A5000 and unexecuted status.

## Before remote execution

Confirm written access to the exact host, allowed public model/data/dependency downloads, maintenance window, jurisdiction, supplier price, transfer/storage charges, permitted use/resale and spending/deletion controls. A fresh paid experiment needs authorization. Do not deploy from a documentation example alone. No production/customer data is approved.

Requirements: authorized Linux x86-64 NVIDIA worker; compatible CUDA12.8 driver; PyTorch2.8.0+cu128; at least16GB advertised VRAM (the measured device has16,724,066,304 visible bytes), >=24GB allocated host RAM, >=12GiB actually available RAM and disk before conversion;50GB disposable container disk was sufficient in the measured session. Whole-host `free` output does not prove allocated RAM. Honor cgroup limits. Keep the Mac a single-process lightweight client. Do not build CUDA images or materialize model weights locally.

The measured prebuilt image was:

```text
runpod/pytorch@sha256:4d1721e62b56d345c83b4fd6090664be6daf9312caab5b2e76f23d8231941851
```

Generate the <=2MB allowlisted code/public-data package with `python3 scripts/package_remote_worker.py --out artifacts/worker-new.tar`. This makes no provider call. Transfer by dedicated SSH only after the host fingerprint is corroborated through an authenticated provider/operator channel. StrictHostKeyChecking=yes, no agent forwarding. Transfer the small archive, never repository/account credentials. Compare archive SHA-256, inspect names and extract into a dedicated `/opt/steppe` directory. Record UTC allocation/ready/upload/install/download/export/check/execute/cleanup events. Start and verify an independent bounded cleanup mechanism before setup, where a disposable resource is authorized. A pre-existing FIBO host must not be deleted.

## Remote commands

The refactored recipe below assembles steps demonstrated on the live Pod. It has not received a second fresh-Pod execution. Stop on any dependency, source hash, output hash, numerical or quality failure; never replace the original lock.

```sh
cd /opt/steppe
df -h .
free -h
nvidia-smi
python --version
python -m venv .convert
.convert/bin/python -m pip install --no-cache-dir --only-binary=:all: -r worker/requirements-convert.txt
timeout 900s env STEPPE_REMOTE_PREPARE=1 .convert/bin/python worker/materialize_shared.py --root /opt/steppe-assets
.convert/bin/python -m pip freeze > /opt/conversion-packages.txt
python -m venv --system-site-packages .runtime
.runtime/bin/python -m pip install --no-cache-dir --only-binary=:all: -r worker/requirements-pod.txt
.runtime/bin/python -m pip freeze > /opt/runtime-packages.txt
.runtime/bin/python -c 'import torch; assert torch.__version__.startswith("2.8.0"); assert torch.version.cuda=="12.8"; assert torch.cuda.is_available(); print(torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory)'
timeout 600s env STEPPE_REMOTE_EXECUTE=1 STEPPE_MODEL_DIR=/opt/steppe-assets/steppe-fp16 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false .runtime/bin/python worker/pod_benchmark.py --out /opt/steppe-results/reference
timeout 600s env STEPPE_REMOTE_EXECUTE=1 STEPPE_MODEL_DIR=/opt/steppe-assets/steppe-fp16 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false .runtime/bin/python worker/compare_cli.py --out /opt/steppe-results/durable-cli
```

Conversion uses pinned Linux MLX CUDA, not CPU. The recorded tensor payload layout normalizes serialization only; complete original hashes remain mandatory. The reference tokenizer configuration is frozen and hashed. Do not execute arbitrary model repository code. Runtime v2 explicitly uses eager FP32 attention scores with FP16 weights. The first native FP16 eager run failed and remains in evidence.

The comparison uses the existing handler and batch CLI, with one cold and three warm runs in each separate process. No central planner, native Serverless queue or production service is exercised. Output directories must be fresh. Copy only small output/receipt/environment/log files back; never download the model or environments to the8GB Mac. Verify reference outputs using `python3 scripts/verify_pod_reference.py <downloaded-reference-directory>`.

For a permitted replay check, copy a completed CLI checkpoint database into a new directory and invoke `worker/batch_cli.py` with the same input/model. Reconcile100 durable outputs and an empty `batch_measurements` list. This proves completed-work replay, not partial-crash recovery. Do not overwrite original evidence.

## Cleanup and billing

Export and hash evidence before terminating the specific authorized disposable Pod. `steppe.pod_guard cleanup` requires its exact identity/image permit and must confirm404. List Pods afterward and inspect account spend/storage. Never delete an operator's existing host, unrelated volumes or data. Stop and request the owner if ownership is uncertain. Revoke worker SSH/API access after evidence/billing collection; keys remain outside Git.

Collect scoped itemized usage from `GET https://api.runpod.io/v2/billing/pods?podId=<owned-id>&bucketSize=hour&lastN=24`. Preserve records/query window and reconcile components before assigning actual cost/duration. Empty/lagged records mean unknown. Account balance differences and top-up receipts are not per-workload invoices. Keep actual, estimated, reserved and uncertain costs separate. If the console/API says billing lags, do not mark commercial acceptance settled.

Primary references: [Runpod Pod API](https://docs.runpod.io/api-reference-v2/pods/create-a-pod), [billing history](https://docs.runpod.io/api-reference-v2/billing/get-pod-billing-history), [MLX safetensors writer](https://github.com/ml-explore/mlx/blob/v0.32.5/mlx/io/safetensors.cpp), [Transformers Qwen2 eager implementation](https://github.com/huggingface/transformers/blob/v4.57.1/src/transformers/models/qwen2/modeling_qwen2.py). Runtime versions, prices and quotas require new live checks before a future experiment.
