# Research registry and limits
Retrieved 2026-11-29. Primary sources only for the findings below. Publication dates unknown unless stated. This is preliminary scope research, not completion of all master-prompt research.

| Source / publisher | Observed capability or statement | Limits / STEPPE implication |
|---|---|---|
| https://docs.skypilot.ai/en/latest/examples/managed-jobs.html — SkyPilot | Managed jobs documentation covers orchestration/recovery | Reuse when remote workload exists; portability/recovery are not new STEPPE inventions |
| https://docs.vllm.ai/en/latest/ — vLLM | Inference, batching, serving, CPU/GPU and classification documentation | Prefer a mature inference runtime; no runtime benchmark performed here |
| https://mlcommons.org/benchmarks/inference-datacenter/ — MLCommons | Standard inference benchmark framework | Useful evaluation reference; this local fixture run is not MLPerf compliant |
| https://docs.together.ai/docs/inference/batch/overview — Together AI | Async JSONL batch inference | Direct overlap with the initial wedge; managed providers may already solve buyer needs |
| https://docs.fireworks.ai/guides/batch-inference — Fireworks AI | Page says new Batch jobs are paused and redirects users to alternatives | Do not build integration against historical Batch assumptions without rechecking current docs |
| https://b300.fibo.cloud/ — FIBO Cloud, page updated 2025-11-20 | Advertises B300 bare metal and phased reservation capacity | Marketing only, not measured availability, a binding quote, permission to resell, or verified legal/privacy claims. Excluded from executable registry |
| https://voyager.mn/cloud — Voyager AI | URL retrieved but no readable body | No capability, price or availability qualified from this retrieval |
| https://docs.runpod.io/serverless/best-practices — Runpod | Retrieval failed | Do not use this as API evidence; adapter not selected or implemented |

No claims of global novelty. Proposed differentiation combines commercial acceptance, empirical qualification, delivery accounting and emerging-market supply; this is unvalidated. One CPU baseline does not test cross-border economics, reliability, resale permission or actual demand.

Uncompleted research: ClusterMAX, Vast.ai, Modal, Nebius, CoreWeave, Crusoe, Emerald AI, broader Mongolian disclosures and current regulations. No export-control or legal determination is made, and no external routing is enabled.

Prior Mongolia package: searched local Documents/Codex filenames for Mongolia/mongolia/steppe and connected Drive for Mongolia and Compute Research. No relevant package identified. Those scoped searches do not establish global absence. No prior 231-configuration sweep or synthetic weather output was imported.

Commercial hypothesis: support/document classification is portable and objectively testable. We have no buyer evidence that it is the strongest segment; example selection is engineering convenience. Before claiming advantage, compare a representative workload with a managed batch provider at equal quality and fully attributable costs, then validate buyer demand. Local zero external charges exclude electricity and hardware and cannot support a margin claim.

## Milestone 2 primary-source update — retrieved 2026-11-29
- MLX install: https://ml-explore.github.io/mlx/build/html/install.html and official MLX LM https://github.com/ml-explore/mlx-lm . Apple Silicon-native inference chosen; actual Python3.14 MLX wheels installed and executed. Versioned packages are in requirements-llm.lock.
- llama.cpp https://github.com/ggml-org/llama.cpp supports local C/C++ inference; viable alternative but would add separate model-format/runtime setup. Not installed or benchmarked.
- Transformers https://huggingface.co/docs/transformers/en/installation uses PyTorch and supports the Qwen architecture. Prepared Linux worker uses this ecosystem; it was not run on NVIDIA.
- Model cards https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct and https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit show Apache-2.0. Exact converted revision/tokenizer/assets pinned locally.
- Dataset card https://huggingface.co/datasets/PolyAI/banking77 identifies CC-BY-4.0,77 intents and train/test splits. Selected four intents before inference; attribution and fixed revisions in data/. SST2 was considered but its viewed card showed unknown licensing; not used.
- Runpod https://docs.runpod.io/serverless/endpoints/send-requests documents async submit/status/cancel, execution policies and duplicate-billing risk on ambiguous POST retries. Adapter reflects that risk and does not retry blindly. https://docs.runpod.io/serverless/pricing and https://www.runpod.io/pricing provide current public pricing; rates are not binding quotes/availability guarantees. See INTEGRATIONS.md for proposed assumptions, not authorization.
- FIBO https://b300.fibo.cloud/ still advertises phased B300 capacity; page date2025-11-20. Its comparison prices, neutrality/privacy and performance statements were not independently validated. Voyager https://voyager.mn/cloud yielded no readable text; RackCorp https://www.rackcorp.mn/ timed out. No access or capacity is qualified.

STEPPE's result is a useful technical delivery workflow, not proof that managed inference providers lack these capabilities. The synthetic benchmark shows circumstances where accounting for throughput/startup/deadlines changes a decision. It establishes no Mongolian price/performance advantage and no paying customer need.
