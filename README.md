# STEPPE — Compute delivery operations
Real local LLM execution, constrained delivery planning, adaptive recovery and inspectable receipts. Local development release; no external provider is connected.

## Run the application
Python 3.14.7 / Apple Silicon was tested. The optional MLX environment currently requires macOS 26 arm64 wheels; MLX is not installed for the dependency-free regression suite.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-llm.lock
.venv/bin/python scripts/prepare_llm.py
HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false .venv/bin/python -m steppe.llm artifacts/llm-baseline
npm ci --prefix ui
npm run build --prefix ui
HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false .venv/bin/python -m steppe.server --port 8765
```

Open http://127.0.0.1:8765. Create → compare → review → approve → actual inference → receipt. A runtime already present in `.venv` and weights in `data/models/qwen` can be reused. Downloads need internet; inference runs offline. Do not overwrite a completed run directory: use a fresh directory for another benchmark. Application contracts each get a separate durable bundle.

## Verify
```sh
python3 -m unittest discover -s tests -v
python3 -m steppe.experiments
python3 scripts/verify_milestone2.py
npm test --prefix ui
```
Browser tests require the local server and an isolated Chrome/Chromium browser; set STEPPE_BROWSER to its executable if Google Chrome is not at the macOS default path. They execute one actual 100-item local run. Tests use synthetic adapters only where explicitly labeled. The original Naive Bayes regression fixture remains runnable with `python3 -m steppe demo --out artifacts/regression-new`.

See evidence/milestone2/REPORT.md for measured results and screenshots, RUNBOOK.md for recovery and operations, and docs/PROVIDER_ONBOARDING.md for future authorized infrastructure. This repository has no remote, public deployment, customer transaction or paid GPU experiment.
