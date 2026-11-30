# Milestone 5 - opened by the user, 30 November 2026 (local, zero-cost)

The user directed continued strategy work on what exists. This opens local work only. Spending, outreach, publication and deployment remain unauthorized, and the Milestone 4 closeout evidence is unchanged.
- Strategy: docs/milestone5/STRATEGY.md. Mongolia sells kilowatt-hours, buyers pay for trusted GPU-hours, and STEPPE becomes the proof layer that connects them.
- New steppe/audit.py implements commit-then-audit acceptance: Merkle commitment, a pre-committed buyer nonce, unbiased derived sampling, plus detection, allowance and deterrence math. scripts/audit_demo.py replays the real NVIDIA and Apple M2 outputs (0 disagreements in 4x100 items; the original native-FP16 run is rejected). Fault-injection cases are labelled synthetic. The reference is replayed from saved measurements, not re-executed live.
- New scripts/site_economics.py is scenario arithmetic only. Mongolia's power and cooling advantage is 1.6-16% of GPU-hour cost and is erased by 1-12 utilization points or a 9-17% cost of capital. Batch payloads are tiny relative to compute.
- Exposed bottleneck: 100-item cross-hardware agreement bounds honest disagreement only at 2.95% or less. A larger agreement study (3,080-item prepared workload) is the next measurement and needs new explicit authorization.
- Evidence: evidence/milestone5/. Tests: 81 total, no model load.

# Current project status - milestone closed,30 November2026

User-directed safe closeout completed. Stop development and autonomous project work here; await a separate product mandate. No new spending, outreach, deployment, trial, subscription, model run or milestone is authorized. The sections below this closeout are historical development records.

## Financial exposure and Runpod resources
- Checked approximately03:58-04:03 UTC. Full Pod API list is empty (hasNextPage=false). Authenticated Serverless, Storage, Cluster and Home views show empty first-resource states. No active endpoint, worker, persistent volume or cluster was found. Restricted endpoint/storage list APIs return403; the signed-in console was used without expanding permissions. The account shows$0.000/hour current spend.
- Auto-pay is Disabled, no payment method is listed, and the Savings Plans billing table has no entries. Recent transactions show the single owner-funded$10 reload. STEPPE activated no recurring subscription, automatic top-up or additional paid hosted service.
- Dedicated Pod billing now contains two scoped hourly records. GPU:$0.14756506797857583; temporary disk:$0.004050925956107676; CPU:$0. Total reported usage:$0.1516159939346835 (about$0.151616). Prepaid balance:$9.8483840074; account-credit consumption:$0.1516159926. Difference:$0.0000000013346835, within$0.00000001 reconciliation tolerance. No known unreconciled charge remains. Historical disk charges are ephemeral Pod disk, not retained storage.
- Current known ongoing financial exposure:$0/hour. No work is reserved or scheduled. Usage is reconciled to the available provider records, not claimed to be an immutable final tax invoice; provider adjustments remain possible. Billed duration is not supplied and has not been invented. The historical$5 experiment cap was respected by reported usage; it authorizes no new spending.
- GitHub Actions has no runs, deployments list is empty, Pages returns404, and the repository remains private. No other paid provider integration was activated by STEPPE; unrelated personal subscriptions are outside this project audit.

## Local runtime closure and preservation
- No active STEPPE development server, MLX/model process, GPU worker, cleanup guard, background service or standard-port listener was found. No STEPPE cron/launchd entry was found. Only transient audit/Git helpers appeared during inspection and finished normally; no application process needed stopping.
- Docker has zero running containers and zero STEPPE containers. Two unrelated stopped containers, shared Docker Desktop, images, volumes and model caches were preserved. Nothing unrelated was stopped or deleted.
- All FIBO proposals, demonstration materials, source-backed research, original/rejected/accepted benchmark evidence and working source are preserved. Original NVIDIA receipt/model/handler bytes remain frozen. The final425,997-byte reviewed FIBO ZIP is intentionally committed as a preservation exception to the generic archive ignore rule after manifest/secret/account/weight checks; other ignored caches, keys, models and execution artifacts remain local.
- Closure evidence, resource/scope limits, exact arithmetic and preservation hashes: evidence/closeout/. Human-readable report: docs/CLOSEOUT-2026-11-30.md. Completed work and this closeout are committed/pushed to private Nomoo0603/steppe; final remote-head verification is part of the handoff. No public release/deployment or message was made.
- Credentials were not broadened, rotated, deleted or extended. The dedicated Keychain credential can be revoked by its owner; no active/scheduled STEPPE job uses it. No persistent account SSH registration was made for the deleted Pod. Credential cleanup instructions remain in docs/milestone4/NEXT-ACTIONS.md.

## Exact outstanding FIBO dependencies - no action authorized now
1. A verified FIBO technical owner, contracting entity/site and an owner-approved contact channel. The personalized outreach and review packet are prepared but unsent; no FIBO participation or agreement exists.
2. Written authorization for an actually available, compatible NVIDIA slot and isolated non-root operator-controlled execution. Confirm GPU/driver/frozen-runtime compatibility, allocated RAM/disk and operator maintenance window; do not assume B300 advertising establishes eligibility. No FIBO API or administrator credential is needed by STEPPE.
3. A written all-in supplier quote with billing unit/minimum, setup, compute, CPU/RAM, storage, transfer, taxes/fees/currency, or explicit sponsored-slot terms. Current capacity, supplier price and commercial terms remain unverified.
4. Transaction-specific hardware-sourcing/export-control, end-user/end-use, data handling, processing-location and managed-service/resale permissions, plus evidence export, retention/deletion, operator responsibilities and revocation arrangements.
5. Separate owner authorization before any contact, paid/sponsored execution, contractual commitment or publication; agree the exact workload, cap and bounded window first. This closeout and the prior one-Pod authorization are not permission for a FIBO run.
6. A genuine prospective buyer with a permitted representative workload, quality/deadline requirements, incumbent baseline, verified switching benefit and willingness to accept/pay for a pilot. The$150/10k offer and economics are conditional assumptions. No interested customer, paid order or Mongolia commercial advantage is demonstrated.

Milestone4 preparation is preserved. External-partner participation and commercial validation are incomplete. Stop here until the user supplies the next product mandate.

---

# STEPPE execution plan — 2026-11-29
Active authorization: user approved the private repository/push and one disposable Runpod experiment, total <=$5 and compute <=$0.60/hour, scoped transfer/deletion and billing limitation acknowledgment. See docs/milestone3/AUTHORIZATION.md. No repeated approval request is needed. Earlier unapproved/status statements below are historical. Access/funding were configured and the single experiment completed; latest status below supersedes historical preparation entries.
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

## Active Milestone 3 — zero-cost preparation
Continue from e0f89ee; exact request saved in MILESTONE3_SPEC.md. Audit consequential benchmark defects; pin upstream model/tokenizer and measurement boundaries; prepare Linux x86-64 CUDA runtime; implement controlled comparison and fail-safe lifecycle/cleanup with honest billing reconciliation; prepare Mongolia pilot materials and publication. No paid resource, external job, publishing, outreach or Git remote without explicit authorization. Real NVIDIA execution and actual billing remain pending authorization and hardware.

## Milestone 3 — actual preparation results
- Audited existing engine/evidence. Findings and fixes: docs/milestone3/AUDIT.md. Preserved working storage, planner, local inference, UI and historical receipts.
- Created an exact shared dense FP16 derivative of the pinned4-bit checkpoint with the installed MLX converter. All model/tokenizer files hashed; trusted manifest baked into worker. Local100-item run:91% accuracy,100% valid,0 disagreements versus original reference,38.1006s workload,10.7297s process-to-ready. Conversion reproduced exactly the same artifact hash on a second pass.
- Built a separate Linux x86-64 image with PyTorch2.8.0+cu128. Offline emulated compatibility check passes338 tensor shapes, no missing/unexpected weights, tokenizer input length matches local reference. CUDA device unavailable: actual NVIDIA kernels remain unvalidated. Found/fixed writable-temp and tokenizer version compatibility defects; no CPU fallback is allowed for an external result.
- Prepared bounded Runpod runner using existing adapter: one owned endpoint per method, quote/settings preflight, at most$1.50 reservation per method, explicit total$5 proposal, job/TTL/session bounds, finally deletion, independent watchdog, post-delete endpoint/worker absence and actual usage reconciliation. Unknown billing remains null, not zero. Tests use injected mock transport and are not infrastructure evidence.
- Compared prospective baselines using primary documentation: direct mature Transformers, native Runpod managed queue and STEPPE wrapper share batching/runtime. SkyPilot/vLLM capabilities acknowledged; no leadership claim or handicapped benchmark.
- Prepared pinned larger Banking77 workload (3,080 test/154 train calibration,77 classes). Not executed; separately versioned task/qualification and remaining budget required.
- Prepared one-page personalized FIBO proposal, four-page pre-experiment publication/executive summary, operator-run offline Linux worker/checkpoints and exact onboarding/setup/protocol. No outreach/publication.
- Preserved UI; added comparison report and clearly pending NVIDIA/cost evidence. Browser workflow and report download tested; desktop/mobile screenshots inspected. Corrected a table highlight that had depended on row order rather than the actual STEPPE row.
- Targeted tracked-file/history size and credential-pattern audit is recorded. No private remote connected, weights committed, paid provider activated or external job submitted.

## Remaining gates — do not claim Milestone 3 fully complete
Physical NVIDIA execution, output-equivalence on that device, actual provider usage/invoice evidence, and the three-method independent-infrastructure comparison await explicit authorization and credentials.
The CUDA runtime image is built/tested with model mounted read-only. A self-contained model-inclusive image has a reproducible packaging script/Dockerfile; local packaging stopped at its disk-space guard (25GB free required after the failed low-headroom attempt). No image/model artifact has been uploaded. Free build space or an owner-controlled build host is needed for that final distribution step; do not bypass the disk guard or delete unrelated user files.
Request only after completed preparation: authorization for at most$5 experiment spend and private model-image distribution, a Runpod key scoped for dedicated endpoint/job operations and billing reads, a private registry target (or operator-provided image), and a confirmed live <=$0.60/h16GB quote. Account funding may require$10 non-refundable credits; funding is separate from the$5 spend cap and is performed by the user. No key is present in the current process environment.
Final packaging result: the later retry exhausted temporary base/context/snapshot/export space and did not create a pilot image. Generated FP16 duplicate removed; hash reproducibility/evidence retained. Guard increased to25GB, no bypass. This is a real build-host capacity blocker in addition to private-upload and GPU authorization. Preserve the tested CUDA runtime and all receipts; no unrelated user data may be deleted to make room.

Docker recovered successfully after a non-destructive Desktop restart. Version29.9.3 and retained CUDA runtime image verified; no task container running. Task-generated FP16 duplicate removed and disposable caches reclaimed; host free space restored to roughly10GB. No unrelated user files/images/volumes were deleted. Final model-image packaging remains blocked by25GB build-headroom requirement.

## Milestone 3 continuation — remote execution, resource limits

Exact request: MILESTONE3_REMOTE_SPEC.md, continuing8e9d28b. The former25GB local-build blocker is superseded by a prebuilt Pod route; a larger computer and custom model-inclusive image are not current prerequisites. AGENTS.md now prohibits repeating the resource incident. The old packaging entry point fails before any Docker work. Existing images/caches, datasets, shared hash, metrics and both research PDFs are preserved; no new model export/inference, x86 emulation, Docker mutation, UI feature or cloud job was run.

Official alternatives investigated: Runpod maintained PyTorch/CUDA templates, GitHub image builder, Docker remote builds, GitHub Actions, separate artifact stores/caches and small worker transfer. Chose one disposable on-demand A5000 Pod using the existing PyTorch2.8/CUDA12.8 image; public registry HEAD/manifest/config verified exact amd64 digest without downloading10.56GB image layers. Public advertised rate$0.27/h, subject to live account quote/availability, <=$0.60/h. No account API or credit claim.

Prepared an allowlisted code/public-data archive, remote-only standard MLX CPU materializer with original hash guards, same-handler cold/three-warm reference runner, independent output reconciliation, and a small Pod identity/quote/cleanup guard reusing the existing management client. No new scheduler/inference implementation. Real conversion on Linux, NVIDIA kernels, SSH transfer and account lifecycle/billing remain untested. If export hashes differ, stop rather than change the reference. A Pod result will not validate native Serverless queues, the older three-method comparison or optimizer advantage.

Private GitHub preparation: connector identity Nomoo0603 verified; no remote exists. Extended secret-pattern audit to nonignored candidates and reachable history; ignored keys/env/archives, retained weight exclusion, clarified third-party licensing. Actions is manual-only, sequential, limited and has no heavy build/model/artifact job; account's remaining included usage is unknown. Current official private Linux runners have8GB RAM/14GB SSD, so do not move the failed25GB build onto one by assumption.

Active procedure, funding/compute/storage distinctions and the single authorization request: docs/milestone3/REMOTE-SETUP.md. Proposed$5 spend/$0.60 hourly maximum remains **unapproved**. Suggested45-minute single-Pod attempt, about$0.21 at advertised A5000 rate before taxes, is an estimate. User funding may require$10 non-refundable credits, separately. No automatic top-ups, persistent volumes, registry uploads, outreach or public publishing. Client guard cannot guarantee a hard provider dollar limit; owner must attend and verify deletion/billing. The advertised CLI termination flag was not found in inspected CLI source; no unsupported server-side timeout promise.

Remaining gates: private repository/upload consent; scoped Runpod key/SSH setup and account funding; explicit spending/owned-Pod deletion/overrun acknowledgment; live quote/driver/resources; exact remote export; actual NVIDIA output/quality/measurements; verified deletion and attributable usage/invoice. Commercial validation remains separate. Tests/results for this continuation are recorded in evidence/milestone3/remote-preparation.json.

## Authorized NVIDIA milestone — completed technical execution

- Created/pushed verified private Nomoo0603/steppe. User funded$10 and stored a restricted expiring key in macOS Keychain; auto-pay disabled. No account credential entered the worker.
- Live quote selected one Secure Cloud RTX2000 Ada at$0.24/hour, EU-RO-1,31GB allocated RAM,50GB ephemeral disk, no persistent mounts. Used the pinned prebuilt Torch2.8/CUDA12.8 image; no local heavy build/model export.
- Standard Linux CPU conversion failed exact hashes. Linux MLX CUDA plus recorded original tensor payload ordering reproduced all five original file hashes. Tiny Mac serialization probe used338 synthetic scalars, no real weights.
- Original native eager FP16 GPU run failed output acceptance. Synthetic overflow diagnosis led to explicit eager FP32-score runtime v2, with unchanged FP16 weights, prompt, dataset, decode settings and acceptance thresholds. Original rejected100 outputs retained.
- Corrected direct reference and existing durable CLI each ran one cold plus three warm100-item invocations. All eight:91%accuracy,100%valid, zero local-reference disagreement. Warm wrapper medians2.205967s and2.244600s; CLI overhead1.7513%, no throughput advantage claim.
- Completed-checkpoint replay resumed100 IDs with zero new model calls. No remote partial-crash injection or central optimizer/Serverless comparison was performed.
- Small output archive downloaded, SHA verified and reconciled before Pod deletion. GET404 and empty full Pod list verified; console current spend$0/hour and auto-pay disabled. Restricted volume-list API denied; no mounts requested, no permission expansion.
- Portable receipt, original artifacts/diagnostics, offline adversarial verifier and private FIBO readiness addendum saved. Current UI evidence panel corrected; historical PDFs preserved.

## Remaining gates

Actual itemized Pod cost/billed duration remain pending provider records (console says one-hour lag). Observed account-credit reduction$0.1516159926 is separate from a Pod invoice. Final commercial acceptance is null. No second paid experiment is authorized.
FIBO pilot requires written access to an isolated compatible host, actual quote/usage terms and a separately authorized window/budget. No outreach, production data, public repository/deployment or publication is authorized. Commercial validation still requires a representative buyer workload and viable full delivery economics.
The refactored remote materializer combines individually demonstrated live steps and unit-tested streaming layout restoration; it has not been rerun on a second fresh Pod. Existing full local-model/browser inference evidence is retained rather than repeated on the8GB Mac.

Final verification: fresh local clone of2c497f4 passed56 tests, all three offline evidence verifiers and lightweight worker packaging without models, credentials or network. UI production build and one read-only browser test passed; desktop/mobile results screenshots inspected. Historical full real-model browser results/PDFs remain unchanged. Latest itemized billing recheck at2026-11-30T03:20:12Z still returned no records. No new work is scheduled; this is the remaining provider-data blocker.

## Milestone4 - provider/commercial preparation

Exact request preserved in MILESTONE4_SPEC.md; continuation from cd0eb0e. No new spending, outreach, publication or deployment authorized.
- Audited immutable NVIDIA receipt, model lock, handler/numerical correction, timings, rejected run and completed replay. New posted itemized billing is partial, kept separately from the frozen receipt; final cost/duration still unknown. No Pods remain at the current read-only check.
- Prepared a small standalone operator-controlled provider kit: non-root Linux preflight, same pinned worker/workload, fixed bounded child phases, completed replay, offline verification, reviewed export and operator-owned cleanup. No external credentials/inbound service/control plane. Runtime/source paths reuse the reference; partner execution untested.
- Updated the existing one-page FIBO proposal with real results; original pre-NVIDIA PDF archived unchanged. Created two-page engineer appendix, six-chapter five-minute offline guided demonstration/presenter notes and disclosure-safe evidence extract. No private repository access needed. PDF renders and desktop/mobile demo inspected; navigation/download/no-outbound-request browser test passed.
- Comparative protocol separates GPU/runtime differences, geography, delivery cost, startup/transfer, replay and operator effort. No energy-price causality or remote partial-crash claim.
- Researched three prospective discovery targets (Bespoke Labs, EliseAI, Zencastr) using primary sources; no interest/budget confirmed. Documented exact switching/disqualification criteria and a conditional$150/10k managed-validation offer, not a transaction or supported new customer-model feature.
- Reproducible unit economics uses measured timing plus explicit price/labor/utilization assumptions. Generic API-price competition fails under modeled costs; a fee-based validation service remains an unvalidated demand hypothesis. Sources, current service availability limitations and transaction-specific legal/permission gates recorded.
-62 unit/control/economics tests pass; one offline demonstration browser test passes. No new local model inference, Docker build, conversion, GPU job, provider deployment, contact or publication.

Milestone4 is preparation-complete for owner review, not commercially complete. Next gates and exact actions: docs/milestone4/NEXT-ACTIONS.md. Require an actual authorized partner and representative buyer evidence before claiming commercial validation.
Fresh local clone of a8efd7f passed all62 tests, reference/billing audit, economics calculation, standalone kit packaging and review-ZIP assembly without models, credentials, network or provider access. The actual extracted kit also reconciled the preserved NVIDIA outputs and refused Mac preflight before Torch/model loading. Fresh-checkout evidence is saved under evidence/milestone4/fresh-checkout.json.
