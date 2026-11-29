# STEPPE execution plan — 2026-11-29
Continued existing repository from 6d9cd82. Exact current request: MILESTONE2_SPEC.md. Section 8.3 restored in PRODUCT.md. Earlier source truncation is now resolved for planning requirements; prior research-package absence does not block work.

## Completed in this milestone
- Preserved the original 14 tests and Naive Bayes regression path.
- Inspected Apple M2 / 8 GB; evaluated current MLX, llama.cpp and Transformers docs; installed pinned isolated MLX runtime.
- Pinned Apache-2.0 Qwen2.5-1.5B MLX 4-bit weights/tokenizer/config/file hashes and CC-BY-4.0 Banking77 revision.
- Calibrated on 12 training-split examples. Froze prompt/threshold before held-out inference. 100 test examples across four preselected labels evaluated: 91% accuracy, no invalid outputs. Actual interruption/checkpoint recovery demonstrated.
- Added one central finite-family planner: eligibility, prices, billing quanta, worker capacity, partitions, startup/transfer, retries, quality, deadlines and budget. Independent exhaustive small-instance comparison covers 50 randomized problems.
- Added observed-throughput local replanning, durable metrics, receipts and independent reconciliation; retained lease/token protections.
- Ran 17 explicitly synthetic scenarios against five baselines; aggregate outcomes and per-attempt evidence saved. Adaptive advantage is conditional, not universal.
- Built React/Radix loopback operations application. Real create/compare/review/approve/inference/receipt flow, actual events, failure messages, cancellation and provider-evidence separation. Desktop/mobile screenshots inspected and refined. Automated browser workflow executes actual inference.
- Prepared one disabled-by-default Runpod async adapter with mocked tests, reservation/uncertain/incurred ledger and ambiguous-POST protection.
- Prepared allowlisted Linux GPU Docker worker and onboarding instructions. Input/pin guards tested without GPU packages.

## Verification and limits
Final reports and commands: EVALS.md and evidence/milestone2/REPORT.md. Real LLM evidence is separate from synthetic planner experiments and historical toy evidence.
The planner is bounded enumeration, not a production multi-cloud scheduler. Live dispatch is local-only. Runpod adapter has not been exercised against an account or wired to production external scheduling.
Docker daemon became available after the local launch attempt. The pinned-base Linux ARM worker image built successfully and passed an offline, non-root import/input/pin smoke test. NVIDIA inference remains unverified. Apple MLX 4-bit and prepared Linux FP16 configurations differ; align precision and validate quality before an economic comparison.
Local service is single operator, loopback only. No production auth, customer-data onboarding, remote attestation or statistical SLA.
No external GPU spend, outreach, publishing, hosted services or remote connection. Private-remote preparation exists; creation/push requires authorization.

## Blockers and next work
No credentials are needed for current local operation. Real reference GPU testing needs an authorized endpoint/account, scoped credentials, explicit budget and acknowledgment of provider billing limits. See INTEGRATIONS.md.
Linux ARM container validation is complete; x86_64/NVIDIA validation still requires an appropriate authorized environment. No NVIDIA GPU is available on the Mac.
Next most valuable engineering step: align the portable worker's inference precision with the local reference, then validate its NVIDIA path on authorized infrastructure before a comparative economics experiment. Next commercial evidence requires a real, representative buyer workload; Banking77 is not proof of demand.

## Failed approaches and decisions
0.5B model failed separate training-split calibration (58.3% with prompt v1, 25% with numeric prompt v2); no held-out inference was run for that model. Kept failed v2 calibration evidence. Chose 1.5B after calibration, retained 65% contract accuracy threshold. Test labels were not used for tuning; public model pretraining contamination remains possible.
Public downloads initially failed under restricted networking, then Python certificate-store mismatch; using system trusted roots resolved download validation without disabling TLS checks. All downloaded assets are public; no provider credentials were requested.
A missing dataset category name was corrected before any evaluation. A simulation edit briefly failed import and was corrected; the final suite and arithmetic checks must pass, not merely source generation.

## Final reproduction
Fresh local clone of c2f36cc passed all28 tests, independent evidence checks and the UI production build. Using the already downloaded pinned runtime/weights cache (not a clean dependency installation), it performed another100 actual LLM inferences:91% accuracy, no invalid outputs,26.496741s end-to-end. Its complete bundle is saved in evidence/milestone2/fresh-checkout/. UI browser suite passed2/2 with actual inference. Final server stopped after QA; model cache and Docker image remain local.
