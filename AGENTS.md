# Steppe engineering instructions

Read README.md, PLANS.md, ARCHITECTURE.md and docs/claims-and-evidence.md before changing anything.

## What Steppe is
Steppe checks whether AI workloads run on third-party infrastructure produce the same outputs as a trusted reference. Mongolia is the proposed first deployment. Grid-peak scheduling is secondary and simulated. Do not turn it into a marketplace, an electricity product or a blockchain.

## Hard rules
- No spending, paid APIs, GPU rental, outreach, posting, deployment or publication unless the user authorizes that specific action. Preparation documents never authorize a run or a message.
- Never commit secrets, account or machine identifiers, private contacts or recipient-specific outreach. Keys live only in environment variables or a secret manager. Moving sensitive text to another public folder does not make it private.
- Never rewrite public Git history without asking.
- Preserve the November NVIDIA evidence byte for byte:
  - `evidence/milestone3/nvidia-reference/`
  - `data/shared-model-lock.json`
  - `worker/`
  - every file hashed in `evidence/closeout/preservation.json` that is still in the tree. That snapshot describes the 30 November tree. Files moved or removed since then are listed in docs/history/README.md and remain in Git history.
- Remote conversions must match every recorded model file hash or stop. Never substitute an upstream checkpoint. New observations go in new evidence folders.
- Label every claim as measured, replayed, unit-tested, simulated or hypothetical. Never call local CPU measurements GPU benchmarks. Label synthetic data and fault injection.
- Output agreement is not model identity, hardware authenticity or correctness. Say so wherever agreement is reported.
- Never tune against held-out data. `steppe/planner.py` is the only constrained optimizer; do not duplicate it.
- No arbitrary submitted commands. Public, non-sensitive data only.
- The website and README must not say the work was made with AI, that it is not peer reviewed, or who has not used it yet. Keep technical scope labels (measured, simulated, synthetic, agreement is not identity). `tests/test_proof_page.py` enforces this.

## Resource contract
The user's laptop is an 8 GB Apple M2. Treat it as a light client. Use concurrency one, check free disk and memory before heavy work, and do not repeat full model exports or local CUDA builds. Skip repeated real-model inference when the saved evidence suffices.

## Checks
Run before every commit:
```
python3 -m unittest discover -s tests
python3 scripts/verify_milestone2.py
python3 scripts/verify_milestone3.py
python3 scripts/verify_nvidia_experiment.py
python3 scripts/audit_repository.py
python3 -m steppe demo --out artifacts/demo
```
The website is generated: edit `scripts/templates/`, then run `python3 scripts/build_proof_page.py` (see docs/website.md). Tests fail if `site/` is stale.

Update PLANS.md when the state of the project changes. Never present local tests as commercial validation.
