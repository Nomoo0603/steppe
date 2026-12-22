# Real-model run of `steppe deliver --llm`: not performed

Checked 22 December 2026. Status: **not run**. No new evidence was produced.

## What the command does

`python3 -m steppe deliver --llm` runs the full delivery path with the pinned local language model:
1. a sealed audit secret;
2. a planned batch;
3. a pause at a simulated peak window, resuming from a checkpoint;
4. a Merkle commitment;
5. the sampled audit;
6. a signed summary.

It uses `LLMEngine` with the MLX adapter. Until now it has been exercised only with a fake adapter in unit tests. The default `deliver`, without `--llm`, uses the Naive Bayes regression engine.

## Why it was not run here

| Requirement | This environment (cloud Linux container) |
| --- | --- |
| Apple Silicon with MLX | No. Linux x86-64, no `mlx` module, no GPU |
| Pinned model files (`data/models/`, MLX 4-bit at revision `8b403126`) | Not present. They exist only on the author's Mac |
| Downloading them | Not done: a large download, and the model host is not on this environment's network allowlist |
| Running on the author's Mac from here | Not possible: the Mac does not offer the repository folder to cloud sessions |

Running it under a different runtime, such as CPU PyTorch, would change the runtime contract. It would no longer test the pinned configuration.

## How to run it on the Mac

The 29 November run used under 1 GB of memory and 25 seconds of inference for 100 requests on the 8 GB M2 (`evidence/milestone2/REPORT.md`). Close other heavy applications, then run from the repository with the prepared virtual environment:

```bash
.venv/bin/python -m steppe deliver --llm --out artifacts/delivery-llm
```

Expected result if the pinned model reproduces its earlier outputs:
- 100 of 100 answers delivered after the pause;
- the sampled audit accepts;
- accuracy is 91%.

Save the output folder under a new evidence directory. Do not overwrite earlier evidence.

## What already stands without it

The real-model evidence is the 29 November Apple M2 run and the 30 November NVIDIA runs. Both are recorded and checked by `scripts/verify_milestone2.py` and `scripts/verify_nvidia_experiment.py`. The sampling audit was replayed on those saved real outputs (`scripts/audit_demo.py`). This run would add one thing: the checkpoint pause and the commitment running inside a live model process, rather than replayed afterwards.
