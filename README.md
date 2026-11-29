# STEPPE — Compute delivery operations
Real local LLM execution, constrained delivery planning, adaptive recovery and inspectable receipts. Local development release; no external provider is connected.

Active continuation: [remote setup and single authorization request](docs/milestone3/REMOTE-SETUP.md). Use the M2/8GB Mac for lightweight development/control only. Local model-inclusive CUDA packaging is disabled; do not repeat large Docker builds, x86 emulation or duplicate FP16 exports. Preserve existing measurements; the next experiment uses a prebuilt disposable GPU Pod after authorization. No physical NVIDIA result or remote Git repository exists yet.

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

## Milestone 3: reference experiment preparation
The shared local FP16 control achieves91% accuracy on the same100 examples and agrees with every original4-bit prediction. The Linux x86 CUDA runtime is separately checked for all338 tensor shapes and tokenizer compatibility. Physical NVIDIA inference and actual billing are still pending explicit authorization; none is implied by container checks.

Use `python3 scripts/verify_milestone3.py` for zero-cost evidence checks and `python3 scripts/package_remote_worker.py` for the small offline code/data package. Read docs/milestone3/REMOTE-SETUP.md before any paid action. The old three-method Serverless pilot remains deferred; a Pod benchmark does not validate Serverless behavior. Review the one-page FIBO proposal and four-page pre-experiment publication in reports/. All drafts remain unsent/unpublished. No private GitHub remote has been created.
