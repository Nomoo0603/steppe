# Historical Milestone 2 onboarding notes

For the current trusted-artifact worker use [Milestone 3 provider package](milestone3/PROVIDER-PACKAGE.md). The revision-env approach below was superseded; do not use it with the current worker.

# Authorized worker onboarding — prepared, not deployed
Never scan infrastructure or invent a provider API. FIBO/Voyager/etc. must grant explicit machine/tenant authorization; manual provisioning by its operator is acceptable.

Prerequisites: Linux x86_64 (or independently validated compatible architecture), NVIDIA GPU/driver/container toolkit, adequate RAM/VRAM/disk, outbound TLS to the pinned model repository only for setup, approved public data, billing/transfer quote and written permission for the intended workload/resale. Record location, hardware/driver/runtime versions, capacity, security constraints, restrictions and revocation contact. Validate current regulations and contractual terms before cross-border customer work; no legal clearance is inferred here.

Package: worker/Dockerfile, worker/requirements.txt, worker/handler.py. Build from repository root using `docker build -f worker/Dockerfile -t steppe-worker:pilot .`. The base image digest is pinned. Before an actual pilot, scan the image and validate CUDA execution on authorized hardware. This build and an offline smoke test were completed on Linux ARM under Docker Desktop. The exact base digest and runtime versions are recorded; x86_64/NVIDIA tests remain mandatory.
Set STEPPE_MODEL_REVISION to the independently verified 40-character upstream Qwen/Qwen2.5-1.5B-Instruct commit. The input allowlist is only id/text, bounded length; no commands, remote URLs or arbitrary model selection. Run non-root with a read-only root filesystem where feasible, a bounded model-cache volume, GPU/memory limits and no host filesystem mounts or public inbound control port. Endpoint/provisioning credentials remain with the operator.
The prepared handler loads FP16 on CUDA and FP32 on CPU. This differs from MLX4-bit. Align precision/model artifacts and revalidate quality before publishing comparative economic claims.

Start with a tiny authorized calibration before the100-item public-data run. Record cold load, transfer, tokens, throughput, invalid outputs, memory, actual bill/usage, failure/recovery and operator time. Ingest only schema-validated results under stable work IDs. Retain output/receipt artifacts locally and reconcile provider charges before releasing reservations.

Stop/revoke: cancel pending jobs, set worker capacity to zero/delete the endpoint or stop the dedicated container, revoke scoped credentials, remove model/data volumes as agreed, verify final usage and retain only authorized audit evidence. Owner performs account/billing actions. No access request or outreach was sent.

Evidence status: FIBO's public B300 page is a dated advertisement, not measured available capacity or authorization. Voyager URL yielded no readable body. RackCorp retrieval timed out. None is execution-eligible. Obtain direct current evidence before populating a verified provider registry.
