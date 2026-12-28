# History

These are earlier documents, kept for the record. They describe the project as it was when they were written, and some of their statements are superseded. For the current state, read [../../README.md](../../README.md), [../../PLANS.md](../../PLANS.md) and [../claims-and-evidence.md](../claims-and-evidence.md).

Relative links inside these files may point at paths from before they were moved. Any file can be viewed as it was on `main` before the 22 December 2026 cleanup at commit `cf67270`:

```bash
git show cf67270:<path>
```

## What moved on 22 December 2026

| Now | Was |
| --- | --- |
| `docs/history/PLANS-through-2026-12-21.md` | `PLANS.md` |
| `docs/history/PRODUCT.md`, `RESEARCH.md`, `EVALS.md`, `INTEGRATIONS.md`, `PROVIDER_ONBOARDING.md` | repository root and `docs/` |
| `docs/history/CLOSEOUT-2026-11-30.md` | `docs/` |
| `docs/history/milestone4/` (`NEXT-ACTIONS`, `STATUS`, `SOURCES`, `COMPARATIVE-PROTOCOL`) | `docs/milestone4/` |
| `docs/history/milestone5/PUBLISH.md` | `docs/milestone5/` |
| `docs/history/mongolia-fact-check-2026-12-04.md` | `docs/milestone5/FACT-CHECK.md` |
| `docs/history/STEPPE-International-Reference-Baseline-pre-experiment.pdf` | `reports/STEPPE-International-Reference-Baseline.pdf` |
| `docs/pilot/engineering-appendix.md` | `docs/milestone4/TECHNICAL-APPENDIX.md` |

## What was removed from the public tree

Removed: unsent outreach drafts, pitch, strategy and business notes, provider-specific proposals and review packets, and the generated private page variant.
- They were written for specific recipients or for internal planning, not for public readers.
- They remain in Git history; history has not been rewritten.
- The removed files include the `docs/milestone4/` FIBO and commercial drafts, `docs/milestone3/FIBO-PILOT-ADDENDUM.md` and `docs/milestone3/PROVIDER-PACKAGE.md`, `docs/milestone5/` strategy and outreach drafts, `reports/STEPPE-FIBO-*`, `reports/STEPPE-Proof-of-Delivery.html`, and the scripts that built them.

## What was removed on 28 December 2026

- `docs/milestone3/AUTHORIZATION.md`: the 29 November approval note for the Runpod experiment, with local credential-storage commands.
- `docs/history/SPEC_RECOVERED.md`: the original project brief, recovered from a chat session.

Both were working notes, not documentation, and neither is evidence. `docs/milestone3/REMOTE-SETUP.md` still links to the first. Both remain in Git history:

```bash
git show 788715b:docs/milestone3/AUTHORIZATION.md
```

## Evidence that did not change

The NVIDIA experiment evidence, `data/shared-model-lock.json`, the worker and the receipts are unchanged. `python3 scripts/verify_nvidia_experiment.py` checks them.

`evidence/closeout/preservation.json` is a 30 November snapshot. Six source files (`steppe/planner.py`, `server.py`, `llm.py`, `engine.py`, `__main__.py` and `ui/src.jsx`) had already changed after it during December development. The moved and removed files above account for the paths it lists as missing.
