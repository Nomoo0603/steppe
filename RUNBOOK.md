# Local operations
Use README.md commands from the repository directory. Optional runtime pinned in requirements-llm.lock; Python 3.14.7/macOS26 arm64 tested. Standard-library regression tests need no MLX package.

Public downloads: `scripts/prepare_llm.py` uses tracked model/dataset commit IDs, saves manifests and downloads safe tensor/tokenizer files into ignored data/models/qwen. Hugging Face cache stays inside ignored data/hf-cache when HF_HOME is set. No Hugging Face token or paid inference is needed. The downloader uses system trusted certificates; never disable certificate checks. Preserve the tracked lock; do not silently update revisions on reproduction.

Run one new CLI experiment with `.venv/bin/python -m steppe.llm artifacts/llm-new`. This explicitly authorizes zero-charge local execution, calibrates then qualifies and executes. Model loading requires macOS accelerator access. Completed evidence directories are immutable in normal operation; select a new name. Interrupted CLI runs can reopen the same SQLite path and finish pending work after expired leases. Never resubmit a completed run as new evidence.

Service: run `.venv/bin/python -m steppe.server --port 8765` after the baseline in artifacts/llm-baseline exists and UI is built. The service uses artifacts/application/engine.sqlite3 and separate per-run JSON bundles. Approve only after reviewing the plan. Only one model process runs at once. Cancel stops scheduling and rejects late ingestion; an inference already in progress may finish computing. Deadline/budget checks precede new work, but a non-preemptible local item can cross its deadline; final acceptance will fail accordingly. No absolute billing-overrun guarantee is made.

The demonstration's deliberate interruption is injected after 30 actual durable results. It reopens SQLite and resumes without repeating accepted work. This is distinct from the separately tested expired in-flight lease fault. User process termination can require lease expiration before recovery. Failed/canceled contracts are terminal; create a new ID.

Verify saved LLM results: `python3 scripts/verify_milestone2.py`; or call `verify_llm_bundle(directory)`. This checks acceptance and artifact consistency without invoking another LLM. Original Naive Bayes bundles use `python3 -m steppe verify <receipt>` plus `verify_bundle` if rerunning that classifier.

Browser tests: start server, then `npm test --prefix ui`. Tests use a separate browser profile and create one real zero-charge contract/run. STEPPE_BROWSER overrides browser path. Screenshots and JSON report are in evidence/milestone2. Stop the server with Ctrl-C after use. This local service is never deployed; the public website is the static site/ folder (see docs/website.md).

For deleting a retained local run, first close its engine/model process, then remove only that run's directory and corresponding records using an operator-controlled migration. No customer data is permitted. Never expose this local service to the network or onboard production customers without auth/tenant isolation.

GitHub: the repository is public at https://github.com/Nomoo0603/steppe. CI (`.github/workflows/test.yml`) runs the standard-library tests on every push and pull request to main. No API keys belong in Git. `.env.example` documents secret names only.

Container validation: `docker build -f worker/Dockerfile -t steppe-worker:milestone2 .` and offline non-root smoke tests passed on Linux ARM. `worker/requirements-linux-arm64.lock` records that image's exact versions; it is not a CUDA environment lock. Docker image retained locally; nothing was pushed.

## Milestone 3 reference preparation
Read docs/milestone3/SETUP.md and EXPERIMENT.md before any external work. `python3 -m steppe.pilot prepare` is offline and cannot spend. No permit is approved by default.
Shared artifact reproduction (needs suitable free disk and Apple accelerator): `.venv/bin/python -m mlx_lm convert --hf-path data/models/qwen --mlx-path data/models/steppe-fp16 --dtype float16 --dequantize`, then `.venv/bin/python scripts/lock_shared_model.py`. Expected hash3a80dae01d55431f77ac9b89268af15969d644be95533f2401edb49b679429b0. The conversion reproduced that hash twice here. Tensor assets remain ignored by Git.
Build CUDA runtime with `docker build --platform linux/amd64 -f worker/Dockerfile.cuda -t steppe-worker:cuda-m3 .`. Offline compatibility tests require bounded writable/tmp even with read-only root. See evidence/milestone3/x86-compatibility.txt; this does not validate NVIDIA kernels.
Self-contained image packaging: `.venv/bin/python scripts/package_pilot_image.py`. It requires at least 25GB free after the shared artifact exists; the current local attempt stopped before building because the original 6GB condition failed; a later attempt exposed greater base-import/snapshot overhead, so the guard is now 25GB. It never pushes an image. After approval, publish privately and use the registry digest, not a mutable tag, in the permit.
Use `python3 scripts/verify_milestone3.py` for independent local arithmetic/artifact checks. PDF source generation uses the bundled reportlab runtime; rendered outputs were visually inspected. No provider key belongs in these documents or artifacts.
