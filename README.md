# STEPPE

[![Engine tests](https://github.com/Nomoo0603/steppe/actions/workflows/test.yml/badge.svg)](https://github.com/Nomoo0603/steppe/actions/workflows/test.yml)

**Open-source delivery software that lets batch AI work pause for a power grid's peak hours and still prove to a buyer abroad that every answer is correct. Tested on a real NVIDIA GPU; waiting for its first Mongolian one.**

**Website: [steppe.works](https://steppe.works). Live audit in your browser: [steppe.works/audit](https://steppe.works/audit)**

## The story in five lines

1. I pinned a small open model (Qwen2.5-1.5B-Instruct) and 100 public Banking77 requests, and recreated the exact model bytes on a rented NVIDIA RTX 2000 Ada.
2. The first GPU run silently returned garbage for all 100 requests: FP16 attention scores overflowed.
3. STEPPE's audit catches that run. The provider commits to every answer first; the buyer's secret then picks which answers to re-check against a trusted reference.
4. After the fix, 8 runs on the GPU scored 91% with zero disagreement against the Apple M2 reference, and a checkpoint replay recovered all 100 results with no new model calls.
5. The whole GPU experiment cost $0.15, reconciled against the provider's billing records.

## Why Mongolia

Mongolia signed ten MoUs for roughly 863 MW of data centres in August 2026, about 47% of its 1,836 MW installed capacity. Last winter its grid ran at full capacity with no reserve, and this winter's peak is projected at 1,956 MW. Always-on data centres would add to that peak. Batch work that pauses for the peak, resumes from a checkpoint and proves its results does not. Sources and a fact check for every figure: [data/mongolia-grid-facts.json](data/mongolia-grid-facts.json) and [docs/milestone5/FACT-CHECK.md](docs/milestone5/FACT-CHECK.md). They are secondary reporting, not ministry data.

## What is in the repository

| Part | What it does | Where |
| --- | --- | --- |
| Commit-then-audit | Merkle commitment, buyer-sealed sampling, re-check against a reference, detection maths | [steppe/audit.py](steppe/audit.py) |
| Grid-flex scheduler | Pauses jobs at a checkpoint during peak windows and resumes after | [steppe/gridflex.py](steppe/gridflex.py) |
| Delivery and certificate | Plan, pause, restart, resume, commit, audit and certificate, end to end | `python3 -m steppe deliver` |
| Site economics | Shows power and cooling are 1.6–16% of GPU-hour cost; utilization and cost of capital decide it | [scripts/site_economics.py](scripts/site_economics.py) |
| NVIDIA reference evidence | Receipts, hashes, the rejected FP16 run and the accepted runs | [evidence/milestone3/](evidence/milestone3/), [report](reports/STEPPE-NVIDIA-Reference-Results.md) |
| Website | Home page and live audit ([site/](site/)), built from [scripts/templates/](scripts/templates/) with one shared nav, footer and style; the audit page's numbers come from evidence only | [scripts/build_proof_page.py](scripts/build_proof_page.py) |

Also included, but secondary: a bounded deadline/budget planner, a local operations UI, a guarded Runpod adapter (prototype, not wired to live dispatch) and an operator pilot kit. Strategy and pitch notes are in [docs/milestone5/](docs/milestone5/).

## Verify it yourself

No model, GPU or API key needed. Python 3 only.

```sh
python3 -m unittest discover -s tests          # 126 tests, about 7 seconds
python3 scripts/audit_demo.py                  # replays the audit on the real NVIDIA and M2 outputs
python3 -m steppe deliver --out artifacts/delivery-check   # grid pause, resume, audit, certificate
```

The evidence verifiers are `scripts/verify_milestone2.py`, `scripts/verify_milestone3.py` and `scripts/verify_nvidia_experiment.py`.

## Check a provider in one command

`python3 -m steppe check` sends a frozen public workload to any OpenAI-compatible endpoint at temperature 0, commits to every answer with a Merkle root, audits a sealed random sample, and compares every answer with a reference you trust. It prints an agreement summary and saves a JSON report.

Try it offline first. These replay the two saved NVIDIA runs: the accepted one, and the first run that silently returned garbage.

```sh
python3 -m steppe check --provider replay --label nvidia-accepted --model Qwen2.5-1.5B \
  --replay evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-1.json
python3 -m steppe check --provider replay --label nvidia-fp16-silent-failure --model Qwen2.5-1.5B \
  --replay evidence/milestone3/nvidia-reference/raw/reference/run-0.json
python3 -m steppe leaderboard artifacts/checks/*.json
```

The first prints 100% agreement and ACCEPT; the second prints 0% and REJECT.

Against a real provider (this costs money, so it asks for `--yes`; the key is read from an environment variable and never written to the report):

```sh
export STEPPE_API_KEY=...   # your key for that provider
python3 -m steppe check --provider openrouter --model <model-id> --reference <trusted-run.json> --limit 100 --yes
```

- **Providers:** `openrouter`, `together`, `fireworks`, `deepinfra`, `groq`, or `custom --base-url <https url>`.
- **Reference:** agreement only means something against the same model and prompt. Run the model once on hardware or a provider you trust, then pass that report as `--reference` for every other provider. The default reference is the Apple M2 run of Qwen2.5-1.5B.
- **Workloads:** `banking77-4` (100 requests, 4 intents, the NVIDIA reference workload) or `banking77-77` (3,080 requests, 77 intents; its prompt is not yet calibrated).
- **Leaderboard:** `python3 -m steppe leaderboard <reports>` prints a Markdown table sorted by agreement.

## What this does not prove yet

- **No Mongolian GPU has run it.** Certificate 001 waits for one operator-controlled GPU-hour.
- **Agreement is measured on 100 items.** That only bounds honest disagreement at about 3%. A prepared 3,080-item set is the next measurement.
- **The output audit fits short, deterministic answers** such as classification. Long-form generation needs activation-level checks such as [TOPLOC](https://proceedings.mlr.press/v267/ong25a.html).
- **The grid study is a simulation** on rule-based peak windows, not real dispatch data. `deliver` runs with a regression classifier; the language-model path is tested with a fake model only.
- **No customer, operator or partner has taken part**, and no commercial advantage for Mongolia is claimed.

## More

- How the system fits together: [ARCHITECTURE.md](ARCHITECTURE.md). Running the local app and real local inference: [RUNBOOK.md](RUNBOOK.md).
- Development log: [PLANS.md](PLANS.md). The pre-launch README and milestone specs: [docs/history/](docs/history/).
- Data and model licences: Banking77 (PolyAI, CC-BY-4.0), Qwen2.5-1.5B-Instruct (Apache-2.0). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [LICENSE](LICENSE).
