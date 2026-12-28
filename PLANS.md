# Plans and current state

Last updated 28 December 2026. The history through 21 December is in [docs/history/PLANS-through-2026-12-21.md](docs/history/PLANS-through-2026-12-21.md).

## Where things stand

- **Positioning.** Steppe checks whether AI workloads run on third-party infrastructure produce the same outputs as a trusted reference. Mongolia is the proposed first deployment. Grid-peak scheduling is a secondary, simulated capability.
- **Measured evidence.** One rented NVIDIA RTX 2000 Ada, 30 November 2026. The first run failed silently (FP16 eager attention overflow, 0/100 valid) and was rejected by its pre-registered acceptance check. Eight runs after the FP32-score fix matched the Apple M2 reference on 100/100 requests. Total cost $0.1516. See [docs/fp16-attention-incident.md](docs/fp16-attention-incident.md) and [docs/claims-and-evidence.md](docs/claims-and-evidence.md).
- **Built after the experiment and unit-tested or replayed only:**
  - the commit-then-audit protocol (`steppe/audit.py`);
  - the provider check (`python3 -m steppe check`, which has never been pointed at a live provider);
  - agreement statistics (`python3 -m steppe agreement`);
  - the reproducibility report format (`scripts/reproducibility_report.py`);
  - the operator pilot kit ([docs/pilot/](docs/pilot/));
  - the grid-flex simulation.
- **Repository map.** [ARCHITECTURE.md](ARCHITECTURE.md) maps the code and [evidence/README.md](evidence/README.md) indexes the evidence folders. Two working notes with private details were removed from the public tree; see [docs/history/README.md](docs/history/README.md).
- **Website.** steppe.works now opens on the audit replay of the recorded GPU runs; the grid simulation has its own page at `/grid`, and `/audit` redirects to the home page. See [docs/website.md](docs/website.md).
- **Designed, not started:** the cross-provider agreement study ([docs/study/protocol.md](docs/study/protocol.md)).
- **No outside participation yet.** No operator, provider, buyer or research partner has taken part.

## Next, in order

1. One operator-run evaluation on a GPU the operator controls, ideally at a Mongolian data centre. The pilot guide and kit are ready. It needs an operator who agrees to run it.
2. The Tier A and Tier B agreement study. Tier B needs a small, explicitly approved API budget. Tier A configurations 2 to 4 need a worker option that does not exist yet.
3. Keep the evidence honest. New results go under new evidence folders and never overwrite the November evidence.

## Standing rules

These are in [AGENTS.md](AGENTS.md): no spending, outreach, deployment or publication without explicit authorization; preserve the NVIDIA evidence and model lock; label simulated and synthetic results.
