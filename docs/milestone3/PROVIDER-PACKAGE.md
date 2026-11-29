# Mongolia design-partner package — prepared, not sent

Primary proposal: reports/STEPPE-FIBO-One-GPU-Pilot-Proposal.pdf (one page). Publication/executive context: reports/STEPPE-International-Reference-Baseline.pdf (four pages, explicitly pre-experiment).

## Public capability evidence
FIBO's b300.fibo.cloud page (dated2025-11-20) advertises B300 bare metal, Docker, PyTorch, SLURM and SSH. Its reservation/phased-supply language does not prove current available capacity. No public provider API, access permission, credit, partnership or resale right was verified.
Voyager's voyager.mn/cloud is a relevant provider URL but returned no readable capability detail. RackCorp Mongolia's site timed out. Neither is eligible for workload execution. A personalized Voyager deployment claim would be unjustified; ask its technical owner for actual hardware and access details before proposing a provider-specific integration.

## Bounded onboarding
Request one owner-authorized NVIDIA GPU (>=16GB VRAM; actual architecture/driver required), Linux x86-64, compatible CUDA driver/container toolkit, >=16GB host RAM preferred, and sufficient image/ephemeral disk space (the prepared full runtime and model are large; confirm actual image size before provisioning). The operator may run the package on an existing machine through Docker or an approved SLURM job. No public API or root account is required. No internet is required during inference when the shared artifact is packaged/mounted.

Verify exact GPU, memory, driver, OS, container hash, model/tokenizer hash, date/location, networking/billing constraints and written authorization before qualifying the worker. Use public CC-BY-4.0 Banking77 data only. No customer documents, credentials or regulated data are onboarded. Obtain current commercial/regulatory clearance before international customer work; this experiment establishes none.

## Secure operator-run command
The validated image is linux/amd64 with CUDA libraries. Real NVIDIA initialization remains a first-run requirement. Mount only the pinned shared model and public dataset read-only, and a dedicated output directory; use a non-root user, no inbound ports, no network, dropped capabilities, no-new-privileges and a bounded writable/tmp directory. Example after approval and image verification:

```
docker run --rm --gpus device=0 --network none --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=256m --cap-drop ALL \
  --security-opt no-new-privileges \
  -v /approved/steppe-fp16:/models/steppe-fp16:ro \
  -v /approved/public-input.json:/input.json:ro \
  -v /approved/output:/output \
  steppe-worker:cuda-m3 python /app/batch_cli.py --input /input.json --out /output
```

Paths are operator-selected examples, not remote-access targets. Ensure output ownership permits UID10001. Prefer an immutable registry image digest after authorized distribution. Never expose the local application service on the provider network.

## Protocol and evidence
Up to45 minutes of bounded execution, agreed rate or explicit pilot-credit terms in advance. Use the same sharedFP16 artifact, task/config, dataset, quality thresholds and batch size as the reference. Record one cold and three warm repetitions if budget permits. Keep direct runtime, provider-managed jobs and STEPPE wrapper conditions equal; do not invent a managed-job API where none exists. Docker/SLURM can be the appropriate mature baseline when the partner already uses it.
Portable batch_cli checkpoints each returned item under a stable ID and binds the checkpoint to artifact/input hashes. Restarting reuses durable results; an in-flight batch may need recomputation. Record interruption as controlled injection when deliberate. Preserve raw outputs, timings, tokens, errors and driver details; do not claim that result hashes prove remote computation.
Actual provider usage and allocated electricity/hardware/operator cost must come from the provider. Unknown cost remains unknown, not free. STEPPE will prepare a provider-reviewed cost-per-accepted-unit packet and identify binding startup/network/quality constraints. No paying demand or workload volume is promised.

## Revocation and teardown
Operator stops the container/job and verifies no process, reservation or persistent service remains. Retain only agreed non-sensitive audit artifacts; remove temporary input/output/model copies as agreed. Revoke any scoped access. External publication and provider attribution require separate consent. For Runpod, additionally delete the dedicated endpoint, verify worker absence and reconcile disk/fee charges; canceling a request alone is insufficient.
