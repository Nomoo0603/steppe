> Historical preparation snapshot. Current authorized NVIDIA experiment is complete and terminated. See reports/STEPPE-NVIDIA-Reference-Results.md and docs/milestone3/NVIDIA-RUNBOOK.md (repository-root paths). CPU conversion and unexecuted/private-remote status below are superseded; itemized billing remains pending.

# Remote NVIDIA reference — consolidated setup request
**Update:** the user has explicitly authorized this package (see [AUTHORIZATION.md](AUTHORIZATION.md)). The approval requests/unapproved states below describe the preceding preparation snapshot. Do not request approval again. Use macOS Keychain service STEPPE_RUNPOD_API_KEY, account steppe, for the API credential; keep all previous budget/resource restrictions. Funding/access and actual measurements must still be verified.

Prepared 2026-11-29, continuing local commit8e9d28b. **Authorized spending remains $0. No Pod, remote repository, upload or remote execution has been created/performed.** This document supersedes model-inclusive local packaging as the next step. Existing research PDFs and measured results are unchanged.

## 1. Recommended approach

Use one disposable, on-demand Runpod RTX A5000 Pod with the official prebuilt PyTorch2.8/CUDA12.8 image. Transfer a small allowlisted worker bundle separately, download the exact public4-bit source on the Pod, and use the standard pinned MLX CPU converter there to recreate and verify the shared FP16 artifact. Run the existing Transformers handler on the NVIDIA GPU. No local Docker work, private image registry, model upload, hosted database or persistent volume is needed.

The public pricing page lists RTX A5000 (24GB VRAM,25GB host RAM) at$0.27/h and RTX3090 at$0.50/h. A5000 is the lowest advertised suitable option among the listed configurations checked; availability, cloud tier, location and actual rate require account-specific verification. Prefer A5000; do not automatically switch hardware. Stop if no compatible live quote <=$0.60/h is available. [Runpod pricing](https://www.runpod.io/pricing), [templates](https://docs.runpod.io/pods/templates/overview).

Pinned prebuilt image (public registry metadata inspected, no layers downloaded):

```text
tag: runpod/pytorch:1.0.2-cu1281-torch280-ubuntu2404
index: sha256:0a360022e8de4375af99430f84e8b38951acc397252163a37ceac7204d01be35
linux/amd64: runpod/pytorch@sha256:4d1721e62b56d345c83b4fd6090664be6daf9312caab5b2e76f23d8231941851
compressed layers: 10,564,340,940 bytes (pulled on Runpod only)
image configuration: CUDA_VERSION=12.8.1
```

The documented Pod API uses this PyTorch2.8 image tag in its example. An existing registry image is not proof its NVIDIA kernels work for our workload. Record the real driver, torch.version.cuda, GPU, memory, Python and installed packages on the Pod. Require PyTorch2.8.0+cu128 and CUDA runtime12.8 for this protocol. [Official image source](https://github.com/runpod/containers/tree/main/official-templates/pytorch), [Pod API](https://docs.runpod.io/api-reference-v2/pods/create-a-pod).

## 2. Why this replaces the image-build blocker

| Option investigated | Decision for this experiment |
| --- | --- |
| Official PyTorch/CUDA Pod + separate code/assets | Selected: existing compatible runtime; one remote machine does preparation and inference. |
| Runpod GitHub image builder | Real supported alternative, but still needs a Dockerfile/build plus a Serverless endpoint and repository access. Defer until Pod CUDA validation. Documented limits:30-minute Docker step,160-minute total window,80GB image; built images are Runpod-only. |
| Docker Build Cloud / remote BuildKit | Technically suitable for offloading builds, but adds a builder, registry, private-upload decisions and potentially subscription/trial charges; unnecessary here. No trial activated. |
| GitHub Actions custom CUDA build | Standard private Linux runner:2CPU,8GB RAM,14GB SSD. Does not meet the previous25GB build-headroom requirement. No CUDA build workflow added. Larger runners require separate cost/access review. |
| Separate private FP16 model store | Avoids repeat conversion once an exact artifact exists remotely; would add storage/upload permissions now. No store created. |
| Public pinned source download + per-Pod cache | Selected: download once with one file at a time; no duplicate laptop copy. Delete with the Pod after results are exported. |
| Lightweight code archive / private Git checkout | Archive selected for GPU transfer: no repository token on Pod, no history upload, no publication. Private GitHub remains version control. |

[Runpod GitHub deployment](https://docs.runpod.io/serverless/workers/github-integration), [Docker remote builds](https://docs.docker.com/build-cloud/), [GitHub runner resources](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), [HF download/cache](https://huggingface.co/docs/huggingface_hub/guides/download).

## 3. Private GitHub setup

Verified connected GitHub identity: `Nomoo0603`. This verifies the connector identity, not repository creation or CLI push permission. Local repository has no remote. Proposed private repository: `Nomoo0603/steppe`; name availability remains unverified. Creating/pushing it requires explicit authorization.

After authorization, use [New repository](https://github.com/new): owner Nomoo0603, name steppe, **Private**, no generated README/license/gitignore. If that name already exists, inspect it and confirm its private ownership before connecting; do not overwrite another project. Or use an authenticated GitHub CLI:

```sh
# Run from this STEPPE repository; only after private upload authorization.
python3 scripts/audit_repository.py
gh repo create Nomoo0603/steppe --private --source=. --remote=origin
gh repo view Nomoo0603/steppe --json nameWithOwner,isPrivate,url
# Confirm isPrivate=true and the intended owner before this upload:
git push --set-upstream origin main
git remote -v
```

GitHub CLI authorization/SSH credential must allow creation of the owner's private repository and source push; neither a token nor private SSH key belongs in Git. For a fine-grained token on an already-created repository, limit it to that repo and Contents read/write; modifying workflow files may require Workflows write. Browser creation plus the user's existing Git authentication avoids a broadly scoped creation token. Never paste a credential into chat or a tracked file. A read-only repository deploy key is sufficient only if later choosing private cloning on a Pod; the archive route needs none.

The audit scans current tracked/nonignored candidates and reachable historical blobs for targeted secret patterns, model filenames and >5MB blobs. It cannot prove absence of every secret. Model caches, all artifact tar files, private permits, outputs, environment files and keys are ignored. `THIRD_PARTY_NOTICES.md` distinguishes Qwen/Banking77 rights from the original toy fixture; public model files are not dedicated to CC0.

GitHub Actions is now **manual only**, contents-read permission, sequential jobs,10-minute timeout/job, no model/CUDA installs, no artifact upload or persistent CI cache. No workflow will automatically run on the first push. Before any manual run, inspect [account billing](https://github.com/settings/billing) and set a$0 overage budget with usage stopped at its limit. Current docs express GitHub Free included compute as$12/month, with500MB artifact storage and10GB repo cache; Pro$18/1GB/10GB. These are shared allowances, not verified remaining credits or promised free usage for this account. Private Linux compute is billed after included usage; no paid Actions authorization is requested. Keep the3.1GB model out of Actions artifacts. [Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## 4. Runpod setup, permissions and funding

1. Open [Runpod billing](https://console.runpod.io/billing). User funds the account, verifies checkout/taxes and disables auto-pay/top-ups. Docs say a new user can start with$10, non-refundable; this is account funding, **not authorization to spend$10**. Existing sufficient balance requires no new deposit. Deployment needs at least one hour's configuration credit.
2. In [Credentials](https://console.runpod.io/user/credentials), add a dedicated SSH **public** key without replacing existing account keys. Private key remains on the Mac under ignored `artifacts/remote/`, permissions0600. We can generate this after approval. Do not send account keys to the Pod.
3. Create a temporary restricted API key for `pods:read`, `pods:write`, `billing:read` and the read-only GPU catalog operations needed for live availability/quote inspection. `pods:write` permits deletion as well as creation; per-Pod restriction is not established by the consulted docs. If the console cannot restrict the key as intended, stop and review its actual permissions rather than silently grant All. No Serverless, registry, S3, payment or organization admin permission is required. Configure `RUNPOD_API_KEY` in the local process environment/password manager; not chat, Git or the archive. Revoke after billing reconciliation.
4. Deploy exactly one dedicated on-demand Pod named `steppe-reference-<session>`, one approved A5000, immutable image above,50GB **container disk**, no persistent/network/global volumes, SSH enabled, only22/tcp exposed, Jupyter disabled, no other HTTP service. Use the live quote and compatible host driver for CUDA12.8. Do not queue a deferred deployment, lock the Pod, change to spot, or auto-upgrade hardware. Record chosen cloud/location and allocated host RAM. A minimal create-body example is retained in `pod-create-template.json`; it is not a deploy command and contains no authorization.
5. Immediately bind the returned Pod ID/name/image/live quote to a private permit copied from `pod-permit-template.json`; only set approved=true after explicit user approval. Begin the cleanup guard at once, before installation/download. Keep the Mac awake and connected and the provider console available throughout the supervised session. Maximum planned lifetime45minutes, all preparation included. If not usable quickly, terminate instead of extending the permit.

[Credentials](https://docs.runpod.io/get-started/credentials), [read scope](https://docs.runpod.io/api-reference-v2/pods/get-a-pod), [write scope](https://docs.runpod.io/api-reference-v2/pods/terminate-a-pod), [billing scope](https://docs.runpod.io/api-reference-v2/billing/get-pod-billing-history).

| Expense | Planning amount; actual remains unmeasured |
| --- | --- |
| Funding, if needed |$10 non-refundable starting deposit per docs; taxes/checkout may differ. User performs separately. |
| A5000 compute |45min at advertised$0.27/h ≈$0.2025; at maximum allowed$0.60/h ≈$0.45. Provisioning, downloads, conversion and idle allocation may all be billable. |
| Temporary50GB container disk |$5/month prorated per second; about$0.0052/45min using a30-day month, rounded reserve$0.01. Record actual disk billing; no persistent storage. |
| Transfer |Runpod docs currently say no data transfer fees. No external artifact store/inference API requested. HF public download subject to availability/rate limits, not an inference service. |
| Private GitHub and CI |No paid plan required by this approach. Actions disabled until included allowance/budget verified; no model artifact storage. |
| Operational reserve |Reserve$1 for this attempt including compute/disk/known fees; leave$4 of proposed$5 uncommitted for uncertainty, not automatic extra experiments. Taxes/other known charges must fit before start. |

Total requested experiment spend **at most$5**, compute **at most$0.60/h**, single Pod, no auto-top-ups. Expected consumption for one45-minute A5000 attempt is about$0.21 before tax, **an estimate rather than a bill**. No software hard dollar guarantee: Runpod's published default account limit is$80/h, not our$5 cap. A lost client/network, failed deletion or delayed billing can exceed a planned limit; explicit acknowledgment is required. [Funding/transfer/limits](https://docs.runpod.io/accounts-billing/billing), [storage](https://docs.runpod.io/pods/pricing).

## 5. Exact execution and cleanup procedure

The following commands are prepared, **not executed on a GPU**. Run only after approval and the live preflight. No large file should return to the Mac.

On the Mac, create and inspect the archive:

```sh
python3 scripts/package_remote_worker.py --out artifacts/remote-worker.tar
tar -tf artifacts/remote-worker.tar
python3 -m steppe.pod_guard watch --permit artifacts/remote/pod-permit.json --out artifacts/remote/control
```

The guard runs in a separate supervised terminal while the operator performs work in another. It checks this exact Pod and requests deletion at deadline or on a detected violation. It does not create resources, execute commands or upload files. Do not run the Serverless pilot runner against a Pod.

Use the provider's direct SSH host/port/user from the Pod Connect panel (needed for SCP). Set up a `steppe-pod` SSH host alias in a private local config. Verify the host-key fingerprint against the authorized Pod's web terminal, then use `StrictHostKeyChecking=yes`; never disable checking or blindly trust `ssh-keyscan`. Copy only the reviewed archive to `/opt/steppe/`, check its SHA-256 against the local package report, inspect member names and extract there. No GitHub or Runpod API key needs to enter the Pod. No agent forwarding.

On the Pod (one process at a time):

```sh
cd /opt/steppe
df -h .
free -h
nvidia-smi
python --version
# Require a compatible Python (prefer3.12), host RAM>=16GB and >=12GiB available
# RAM/free disk before preparation. The converter enforces available RAM/disk.
python -m venv .convert
.convert/bin/python -m pip install --no-cache-dir --only-binary=:all: -r worker/requirements-convert.txt
timeout 900s env STEPPE_REMOTE_PREPARE=1 .convert/bin/python worker/materialize_shared.py --root /opt/steppe-assets
# STOP on any pinned-file mismatch. Do not edit the manifest or change model.
.convert/bin/python -m pip freeze > /opt/conversion-packages.txt
python -m venv --system-site-packages .runtime
.runtime/bin/python -m pip install --no-cache-dir --only-binary=:all: -r worker/requirements-pod.txt
.runtime/bin/python -m pip freeze > /opt/runtime-packages.txt
.runtime/bin/python -c 'import torch; assert torch.__version__.startswith("2.8.0"); assert torch.version.cuda == "12.8"; assert torch.cuda.is_available(); assert torch.cuda.get_device_properties(0).total_memory >= 16*1024**3; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_name(0))'
timeout 600s env STEPPE_REMOTE_EXECUTE=1 STEPPE_MODEL_DIR=/opt/steppe-assets/steppe-fp16 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false .runtime/bin/python worker/pod_benchmark.py --out /opt/steppe-results
```

Log UTC Pod-create/ready, upload, package install, asset download/conversion/hash verification and benchmark process launch/finish separately. `nvidia-smi`/packages/environment evidence is mandatory. Isolated conversion uses CPU MLX, not CUDA inference. It preserves mlx0.32.5/mlx-lm0.32.2/Transformers5.24.1/tokenizers0.23.3; inference preserves PyTorch2.8/Transformers4.57.1 in another environment. No source builds or alternate checkpoints on dependency failure.

Copy only the small `/opt/steppe-results/`, artifact-verification.json, package lists, environment/timing logs to ignored `artifacts/remote/`. Do not copy weights, virtual environments or container layers. Run locally:

```sh
python3 scripts/verify_pod_reference.py artifacts/remote/steppe-results
python3 -m steppe.pod_guard cleanup --permit artifacts/remote/pod-permit.json --out artifacts/remote/control
```

Cleanup sends DELETE only when Pod ID, dedicated name and immutable image match the approved identity. Poll GET until404; also inspect the Pods console for absence. Stopping the process or stopping the Pod alone is insufficient. No persistent volume was requested; if any unexpected separately billable resource appears, inspect ownership and obtain permission before deleting unrelated data. On timeout, download failure, hash mismatch or quality failure, retain small failure evidence and terminate immediately. Cleanup is permitted even after the experiment permit expires.

Retrieve scoped usage with `GET https://api.runpod.io/v2/billing/pods?podId=<owned-id>&bucketSize=hour&lastN=24`, using the local key. Preserve raw records, exact query window and hash; sum `gpuAmount`, `cpuAmount`, `diskAmount`, `totalAmount` for this Pod, include setup time, reconcile component totals and compare with estimates. Missing/lagged records are **unknown**, not$0. Repeat after billing lag and retain the final account usage/invoice evidence; do not assign the full deposit or account-wide balance delta to this workload. Report billed duration only when provider usage supports it, otherwise retain client allocation duration as an estimate. Technical output verification does not establish settled commercial acceptance.

Both automatic and manual cleanup require user consent to deleting this dedicated disposable Pod. The provider CLI documentation advertises `--terminate-after`, but inspected `runpodctl` create source blob02de706… does not register that flag and the consulted REST schema has no verified hard lifetime field. Do not rely on it. The client guard and attended console are operational controls, not guaranteed provider-side spending enforcement. [Manage/delete Pods](https://docs.runpod.io/pods/manage-pods), [billing API](https://docs.runpod.io/api-reference-v2/billing/get-pod-billing-history), [inspected CLI source](https://github.com/runpod/runpodctl/blob/main/cmd/pod/create.go).

## 6. Protocol addendum: what changes and what stays fixed

**First experiment is one independent Pod reference, not the prior three-method Serverless comparison.** Reuse exact dataset, shared FP16 bytes/hash, prompt, greedy4-token decoding, batch8, EOS/left padding, eager attention and cache settings. One process-cold100-item repetition plus three warm repetitions. Preserve frozen acceptance: accuracy>=65%, valid>=95%, <=3 percentage-point accuracy change and <=5% prediction disagreement versus local FP16, ID/token/schema reconciliation. Reject and stop further repetitions on failure. No test-label tuning.

The benchmark reuses `worker/handler.py`; completed repetition outputs are durable/idempotent checkpoints. A restarted process is explicitly another cold phase; verifier flags when the clean cold+three-warm schedule was not achieved. In-flight repetition may be recomputed. Existing `batch_cli.py` retains32-item SQLite recovery for partner delivery; no new distributed scheduler was built. Natural failure overhead is unmeasured unless it happens; deliberate recovery experiments remain separately gated.

Preserve the original Serverless three-method protocol as deferred. Pod results do **not** qualify Serverless cold starts, native managed queues, serverless billing, or STEPPE optimizer superiority. Existing synthetic planning comparisons remain synthetic. Local MLX used batch1; GPU reference uses the previously frozen GPU batch8. Separate device/runtime/batch differences; do not describe any timing ratio as an isolated hardware advantage. The100-example/four-intent subset establishes engineering comparability, not commercial generalization or Mongolian competitiveness. Full77-class workload remains unexecuted.

## 7. Remaining gates and requested authorization

- Exact FP16 files are currently absent locally; source4-bit cache and the authoritative lock/evidence remain. Linux CPU conversion is prepared using a standard library, **not executed**. Cross-platform tensor arithmetic/serialization/tokenizer export may differ. Every file must match the original hashes; if any mismatch occurs, stop, preserve diagnostics and terminate. We will not replace the checkpoint or relabel mismatching bytes. A failed conversion may consume a small part of the approved remote budget without producing a GPU measurement.
- Live A5000 availability/rate, restricted-key support, image pull/driver/runtime compatibility, sufficient remote RAM/free disk and actual billing access require an authorized account.50GB disk is a conservative remote provision, not measured uncompressed headroom. Abort if available resources fail preflight; no automatic storage expansion.
- No physical NVIDIA result, provider bill, private Git remote or commercial validation exists yet. Mock tests cover safety/verification behavior only. No research PDF was revised in this continuation because no new experiment was performed.

**Single setup approval requested:** create/connect/push `Nomoo0603/steppe` as private; privately transfer the reviewed small code/public-data bundle to one disposable Runpod Pod and allow its pinned public model/dependency downloads; authorize at most$5 total experiment spend at <=$0.60/h compute, no top-ups/persistent storage, <=45-minute supervised attempt; consent to deleting that exact dedicated Pod; acknowledge that client controls cannot guarantee all external billing overruns. Separately configure the scoped key/SSH access and any required account funding. This document alone is not approval.
