# Steppe

[![Tests](https://github.com/Nomoo0603/steppe/actions/workflows/test.yml/badge.svg)](https://github.com/Nomoo0603/steppe/actions/workflows/test.yml)

**Steppe tests whether AI inference on someone else's GPUs reproduces a trusted reference.** A GPU site or inference provider runs a frozen public workload. Steppe compares every answer with a reference run and writes a report anyone can re-check.

- **Website:** [steppe.works](https://www.steppe.works)
- **Audit replay in your browser:** [steppe.works/audit](https://www.steppe.works/audit)
- **What happened:** [incident report](docs/fp16-attention-incident.md)
- **What every number rests on:** [claims and evidence](docs/claims-and-evidence.md)

## What happened on a rented GPU

In November 2026 I ran Qwen2.5-1.5B-Instruct on 100 public Banking77 requests on one rented NVIDIA RTX 2000 Ada, after recreating the pinned FP16 model files byte for byte on that machine. The first run returned `!!!!` for all 100 requests and raised no error.

In FP16 eager attention, Q·Kᵀ was computed before scaling. A diagnostic on synthetic input found scores up to 262,995 against FP16's limit of 65,504. The run's acceptance check rejected it. Computing attention scores in FP32 fixed it.

| Run | Valid answers | Agreement with reference | Accuracy vs dataset labels |
| --- | ---: | ---: | ---: |
| First GPU run, FP16 eager attention | 0 / 100 | 0 / 100 | 0% |
| 8 runs after the fix (4 direct, 4 through the durable runner) | 100 / 100 each | 100 / 100 each | 91% each |
| Reference: Apple M2, MLX, the same FP16 files | 100 / 100 | n/a | 91% |

Other results from the same session:
- All 5 model-file hashes matched.
- A checkpoint replay recovered 100 results with no new model calls.
- The session cost $0.15 in total, reconciled with the provider's billing.

**Agreement and accuracy are different measurements.** Agreement says the GPU reproduced the reference. Accuracy says how often the model is right. The same 9 requests are wrong on both machines.

## How it works

1. **Freeze.** Model files, prompt, chat template, decoding settings and public data are pinned by hash.
2. **Run.** An operator runs the workload on their own hardware, with no credentials shared ([pilot kit](pilot/)). Alternatively, `steppe check` calls any OpenAI-compatible endpoint.
3. **Compare.** Every answer is compared with a reference run on hardware you trust. Validity, agreement and accuracy are reported separately.
4. **Commit and sample.** Use this when re-running everything on trusted hardware is too expensive. The operator commits to all answers with a Merkle root, then a secret sealed before the run picks which answers to re-run. If *b* of *n* answers are wrong, a sample of *k* misses them all with probability C(n−b, k) / C(n, k).
5. **Report.** A JSON receipt with hashes, raw outputs, disagreements and stated limitations.

| Part | Where |
| --- | --- |
| Commitment, sealed sampling, detection maths | [steppe/audit.py](steppe/audit.py) |
| Provider check and comparison | [steppe/check.py](steppe/check.py) |
| CUDA worker, FP32-score attention, benchmark acceptance | [worker/](worker/) |
| Operator-run pilot kit (preflight, bounded run, offline verify) | [pilot/](pilot/), [docs/pilot/](docs/pilot/) |
| Durable checkpoints, receipts, planner | [steppe/engine.py](steppe/engine.py), [steppe/planner.py](steppe/planner.py) |
| Recorded GPU evidence: accepted and rejected runs, hashes, billing | [evidence/milestone3/nvidia-reference/](evidence/milestone3/nvidia-reference/) |

## Quick start

Python 3.10 or later, standard library only. No GPU, model or API key is needed.

```sh
python3 -m unittest discover -s tests                 # the full test suite, a few seconds
python3 scripts/verify_nvidia_experiment.py           # recomputes the accepted and rejected GPU runs from evidence
python3 scripts/audit_demo.py                         # replays the sampling audit on the saved outputs
python3 -m steppe check --provider replay --label fp16-failure --model Qwen2.5-1.5B \
  --replay evidence/milestone3/nvidia-reference/raw/reference/run-0.json   # 0% agreement, REJECT
```

To check a network provider (paid; it refuses to send without `--yes` and reads the key from `STEPPE_API_KEY`):

```sh
python3 -m steppe check --provider openrouter --model <model-id> --reference <trusted-run.json> --yes
```

Agreement only means something against a reference for the same model, prompt and decoding. No network provider has been checked yet.

## Limits

- **Output agreement does not prove which model or hardware ran**, that answers are correct, or that anyone acted in bad faith. Disagreement can come from precision, kernels, batching, chat templates or quantization.
- **Short labels are a coarse signal.** Small numerical drift often leaves a label unchanged. Logprobs or long greedy generations are more sensitive.
- **100 requests on one GPU.** Zero disagreements in 100 bounds the true rate at about 3% (95%). The 8 runs repeat one configuration.
- **The reference can be wrong too.** Here it shares the model's 9 errors.
- **Not yet done:** no network provider or Mongolian site has been checked, and no operator or customer has taken part.
- **Secondary parts are simulated or use a stand-in model.** `steppe deliver` runs end to end with a small regression classifier; its language-model path has been tested only with a fake model. Grid-aware scheduling is a simulation.

## What I want to find out next

1. **Does the same frozen workload reproduce across GPU types and inference providers, and where does it diverge?** The protocol uses 3,080 Banking77 requests plus more sensitive signals: [docs/study/protocol.md](docs/study/protocol.md).
2. **Is a workload acceptance test useful to the people who run GPUs?** The first deployment I am looking for is one GPU at a Mongolian data centre. Mongolia is building data-centre capacity, reported as roughly 863 MW across ten MoUs in August 2026, and new sites need a way to show buyers abroad what their hardware produces. The figures are in [docs/mongolia.md](docs/mongolia.md).

## Get involved

- **Operators:** run a free one-GPU evaluation. Your engineer runs it, nothing needs access to your systems, and results stay private unless you agree otherwise. See [docs/pilot/](docs/pilot/).
- **Engineers and researchers:** criticism of the method is the most useful thing you can send, especially on reference choice, sampling and what agreement can show.

Open an [issue](https://github.com/Nomoo0603/steppe/issues) or reply to the message that brought you here.

## Repository notes

- Engineering log: [PLANS.md](PLANS.md).
- Earlier specifications and planning: [docs/history/](docs/history/).
- How the parts fit: [ARCHITECTURE.md](ARCHITECTURE.md).
- Banking77 is CC-BY-4.0 (PolyAI) and Qwen2.5-1.5B-Instruct is Apache-2.0; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Code is MIT ([LICENSE](LICENSE)).
