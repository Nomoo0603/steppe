> Historical README from before the public launch (kept for the record). Links are relative to the repository root.

> Project closed at the user's request on30 November2026. No active STEPPE cloud/local workloads; reported usage reconciles to about$0.151616. See PLANS.md and docs/CLOSEOUT-2026-11-30.md for current status; earlier billing-pending statements are historical. Await the next mandate.

# STEPPE — Compute delivery operations

Real local LLM execution, constrained delivery planning, durable checkpoints and inspectable receipts. One private Runpod NVIDIA reference experiment is completed and its Pod terminated. The application remains a loopback development workspace; no live external dispatch or public deployment is enabled.

Private repository: https://github.com/Nomoo0603/steppe . Actual results and limitations: [NVIDIA report](reports/STEPPE-NVIDIA-Reference-Results.md), [machine-readable receipt](evidence/milestone3/nvidia-reference/compute-receipt.json), [FIBO pilot addendum](docs/milestone3/FIBO-PILOT-ADDENDUM.md).

## Verify recorded evidence — lightweight, no model or cloud key

```sh
python3 -m unittest discover -s tests -v
python3 scripts/verify_milestone2.py
python3 scripts/verify_milestone3.py
python3 scripts/verify_nvidia_experiment.py
python3 -m steppe demo --out artifacts/demo-fresh
```

Use a fresh demo output directory. The real NVIDIA result uses the exact original FP16 derivative,100 public Banking77 inputs in four classes, one cold and three warm runs per method. All eight runs:91%accuracy,100%valid, zero disagreement. Warm medians: direct2.205967s; durable CLI2.244600s. Historical failed runs are retained. No claim of optimizer leadership, Mongolian competitiveness or production customer demand.

Final itemized billing is pending; account-credit reduction$0.1516159926 is not a per-Pod invoice. The Pod was deleted, list empty, and console spend rate$0/hour. No second paid resource is authorized. Original research PDFs remain unchanged and private.

## Application

```sh
npm ci --prefix ui
npm run build --prefix ui
python3 -m steppe.server --port 8765
```

Open http://127.0.0.1:8765. The evidence panel and recorded results require no model import. New local execution needs the optional runtime/assets below. Read-only browser check (does not run inference):

```sh
npm test --prefix ui -- readiness.spec.js
```

The full browser suite performs actual local inference. Do not repeat it merely for documentation/status changes on the8GB Mac. Browser checks use an isolated Chrome process and concurrency one; set STEPPE_BROWSER if needed.

## Optional real local execution

The existing pinned MLX4-bit cache/runtime can be reused. Apple M2/8GB was tested. Do not recreate the removed dense FP16 artifact, build CUDA images, emulate x86 or duplicate weights locally. Only request a fresh actual model run when evidence or code changes warrant it.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-llm.lock
.venv/bin/python scripts/prepare_llm.py
HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false .venv/bin/python -m steppe.llm artifacts/new-local-run
HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false .venv/bin/python -m steppe.server --port 8765
```

Create → compare → review → approve → actual local inference → receipt. No paid key is read by this application. Models/data/runtime are pinned; outputs must reconcile with the contract. Downloads need internet; inference runs offline. No production/customer data is approved.

## Authorized remote worker

[NVIDIA runbook](docs/milestone3/NVIDIA-RUNBOOK.md) documents the measured prebuilt runtime, successful exact CUDA conversion, explicit numerical correction, small worker package, acceptance checks, cleanup and billing. Its consolidated converter is unit-tested and based on live successful steps; a second fresh-Pod reproduction was not purchased. External paid execution requires a new scoped authorization.

Architecture: Python/SQLite authoritative planner and engine, React/Radix interface, allowlisted offline worker, versioned model/data/contract/receipt evidence. See ARCHITECTURE.md, PLANS.md, RUNBOOK.md and INTEGRATIONS.md. Synthetic planner experiments and historical local-model results remain clearly separated from real NVIDIA measurements. All proposals remain unsent/unpublished.

## Milestone4 - FIBO review materials

[Provider preparation and remaining gates](docs/milestone4/NEXT-ACTIONS.md), [five-minute offline guided demonstration](reports/STEPPE-FIBO-Five-Minute-Demo.html), [updated one-page FIBO brief](reports/STEPPE-FIBO-One-GPU-Pilot-Proposal.pdf), [engineer appendix](reports/STEPPE-FIBO-Technical-Appendix.pdf), [commercial analysis](docs/milestone4/COMMERCIAL-REVIEW.md) and [unsent outreach](docs/milestone4/FIBO-OUTREACH-DRAFT.md). No Mongolian host, customer or commercial validation exists yet; no new spend or outreach is authorized.

```sh
python3 scripts/audit_reference_release.py
python3 scripts/pilot_economics.py
python3 scripts/package_provider_kit.py --out artifacts/provider-kit-new.tar
python3 scripts/build_provider_review_packet.py
npm test --prefix ui -- pilot-demo.spec.js --reporter=list
```

The final command uses local HTML only; no local model or service. The reviewed final ZIP is now versioned privately at closeout; its source/PDF/demo files and checksum are preserved. Other generated archives remain ignored. PDF/demo regeneration uses scripts/build_milestone4_materials.py with ReportLab; it does not execute any workload. No private repository access is needed to review the prepared ZIP. This is a guided recorded-artifact demo, not a video or live GPU run.

## Milestone5 - proof layer strategy (local, zero-cost)

[Strategy](docs/milestone5/STRATEGY.md): commit-then-audit acceptance on real two-vendor outputs, and scenario economics showing that utilization and cost of capital, not power price, decide Mongolian GPU-hour cost. No spend, outreach or publication is authorized.

```sh
python3 scripts/audit_demo.py
python3 scripts/site_economics.py
python3 scripts/grid_flex_study.py
python3 -m steppe deliver --out artifacts/delivery-new
python3 scripts/build_proof_page.py
```

The shareable page is [reports/STEPPE-Proof-of-Delivery.html](reports/STEPPE-Proof-of-Delivery.html). It opens offline and runs a live audit of the real outputs in the browser. Talk track: [PITCH.md](docs/milestone5/PITCH.md).
