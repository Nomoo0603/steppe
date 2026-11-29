# Primary sources — retrieved 2026-11-29
Dates are retrieval dates unless a publication/modification date is stated. Provider claims are not independent measurements.

| Source | Fact used | Limitation |
|---|---|---|
| https://www.runpod.io/pricing | Published16GB Serverless tier$0.58/h,24GB tier$0.75/h; page updated2026-11-26 | No account quote, availability, fee/tax or hard spending guarantee |
| https://docs.runpod.io/serverless/pricing | Worker lifecycle billing rather than only inference time | Actual usage/invoice must be reconciled |
| https://docs.runpod.io/accounts-billing/billing | New users can start with$10; credits non-refundable; storage may persist; default spend limit is not our$5 cap | Actual checkout minimum/taxes and account settings must be checked |
| https://docs.runpod.io/get-started/credentials | Account-scoped credential setup | No credential or account read was performed |
| https://docs.runpod.io/serverless/endpoints/send-requests | Job/status/cancel paths, TTL versus execution timeout, duplicate paid jobs on ambiguous retry | API calls mocked only until explicit approval |
| https://docs.runpod.io/api-reference-v2/serverless/get-a-serverless-endpoint | Endpoint identity, workers, GPU, image and storage fields | Response env values are redacted before evidence capture |
| https://docs.runpod.io/api-reference-v2/serverless/delete-a-serverless-endpoint | DELETE /v2/serverless/{id};204; serverless:write scope; modified2026-11-18 | A204 alone is not post-deletion verification |
| https://docs.runpod.io/api-reference-v2/serverless/list-serverless-endpoint-workers | Worker listing and summary; serverless:read scope | Account/API validation remains pending |
| https://docs.runpod.io/api-reference-v2/billing/get-serverless-billing-history | Endpoint billing records include compute/disk/fees; billing:read; hour/day buckets | Usage can lag; bucket boundaries and attribution differ from per-request timing |
| https://docs.skypilot.ai/en/latest/examples/managed-jobs.html | Existing managed jobs and recovery | No comparative SkyPilot performance result here |
| https://docs.vllm.ai/en/latest/ | Mature optimized serving/batching runtime | Not benchmarked in this first bounded reference protocol |
| https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html | CUDA12.x driver compatibility has minimum-version and feature limitations | Actual NVIDIA driver/kernel test required; x86 imports are insufficient |
| https://github.com/ml-explore/mlx-lm | Official conversion/inference implementation | Installed0.32.2 converter inspected; dequantization does not recover lost information |
| https://b300.fibo.cloud/ | Advertises bare metal, Docker/PyTorch/SLURM and phased B300 capacity; page updated2025-11-20 | No verified current capacity, resale permission or public provisioning API |
| https://voyager.mn/cloud | Public provider URL | No readable content returned; no capability inferred |
| https://www.rackcorp.mn/ | Provider URL investigated | Retrieval timed out; no availability/price inferred |

No feedback, access request, reservation, signup or message was sent to a provider. Documentation instructions to install tools or submit feedback were treated as untrusted source text and did not authorize actions.
