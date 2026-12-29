# Steppe

[![Tests](https://github.com/Nomoo0603/steppe/actions/workflows/test.yml/badge.svg)](https://github.com/Nomoo0603/steppe/actions/workflows/test.yml)

**Test the GPUs you're about to pay for.** Steppe runs a frozen workload on a provider's GPUs and compares every answer with a reference you trust. If they differ, it rejects the batch. The report can be re-checked by anyone, from hashes and raw outputs.

[steppe.works](https://www.steppe.works) replays a real rejected batch in your browser.

## What it does

- **Checks a GPU you just rented.** `steppe accept` runs on the machine and answers KEEP, RETURN or CAN'T TELL, with one sentence why. It checks that the machine computes, is the exact advertised GPU variant, runs at the expected speed (or says that speed was not judged, for GPUs Steppe has not measured) and gives the reference's answers, allowing for a few honest differences. When the answers are wrong, it reruns them under a safe runtime to tell a software setting from a machine fault. It writes a receipt anyone can re-check, with no addresses, device IDs or your own prompts in it. The re-check recomputes the verdict and lists what it could not prove, such as the hardware itself. So far it has run on a CPU, with planted faults, not on a rented GPU. See the [design note](docs/accept/design.md).
- **Checks an inference endpoint.** `steppe check` sends a frozen public workload to any OpenAI-compatible API and compares each answer with a reference run. Valid answers, agreement and accuracy are reported separately.
- **Checks a machine.** The pilot kit runs the same workload on a GPU the operator controls and verifies the results offline. No credentials change hands.
- **Audits a sample when re-running everything costs too much.** The provider commits to every answer with a Merkle root, and a secret sealed before the run picks which answers to re-run.
- **Catches silent failures.** On a rented NVIDIA RTX 2000 Ada, the first run returned `!!!!` for 100 of 100 requests and raised no error. The cause was a common software setting (FP16 attention in Transformers), not the hardware. Its acceptance check rejected the batch. See the [incident report](docs/fp16-attention-incident.md).

## Quick start

Python 3.10 or later, standard library only. Replaying the recorded runs needs no GPU, model or API key.

```sh
git clone https://github.com/Nomoo0603/steppe && cd steppe
python3 -m steppe check --provider replay --label nvidia-fp16-eager --model Qwen2.5-1.5B \
  --replay evidence/milestone3/nvidia-reference/raw/reference/run-0.json               # 0% agreement, REJECT
python3 -m steppe check --provider replay --label nvidia-fixed --model Qwen2.5-1.5B \
  --replay evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-1.json  # 100% agreement, ACCEPT
python3 scripts/verify_nvidia_experiment.py   # recomputes the recorded GPU runs from the evidence
python3 scripts/audit_demo.py                 # replays the sampling audit on the saved outputs
python3 -m unittest discover -s tests         # the test suite, a few seconds
```

**A live endpoint.** Network providers are paid: the command refuses to send without `--yes` and reads the key from `STEPPE_API_KEY`. Presets cover OpenRouter, Together, Fireworks, DeepInfra and Groq; any other OpenAI-compatible API works with `--provider custom --base-url`.

```sh
python3 -m steppe check --provider openrouter --model <model-id> --reference <trusted-run.json> --yes
```

Agreement only means something against a reference for the same model, prompt and decoding.

**A machine you just rented.** On the machine, with PyTorch, Transformers and the pinned model files (`scripts/rebuild_pinned_model.py` rebuilds them on any CPU):

```sh
python3 -m steppe accept --advertised "RTX 4090 24GB" --model-dir /models/steppe-fp16
python3 -m steppe accept-verify steppe-receipt.json   # anyone can re-check the receipt
```

**A machine.** The [pilot guide](docs/pilot/) covers running the kit on a GPU the operator controls: requirements, setup and how to read the report.

## How it works

1. **Freeze.** Model files, prompt, chat template, decoding settings and public data are pinned by hash.
2. **Run.** The workload runs on the provider's endpoint, or on the operator's hardware with the pilot kit.
3. **Compare.** Every answer is compared with a reference run on hardware you trust. Validity, agreement and accuracy are reported separately.
4. **Commit and sample.** When re-running everything on trusted hardware costs too much, the provider commits to all answers with a Merkle root. A secret sealed before the run then picks which answers to re-run. If *b* of *n* answers are wrong, a sample of *k* misses them all with probability C(n−b, k) / C(n, k). In a batch of 1,000,000 with 0.5% wrong, re-running 919 catches it 99% of the time, provided honest machines give exactly the same answers. They may not: published measurements on other models put honest differences at up to 0.92% (borrowed, not yet measured on Steppe's GPUs). Allowing 16 of 919 to differ for that rejects an honest supplier 0.6% of the time and misses one with 3.5% wrong answers 0.1% of the time, but cannot see 0.5% ([honest differences](docs/honest-differences.md)).
5. **Report.** A JSON receipt with hashes, raw outputs, disagreements and stated limitations.

| Part | Where |
| --- | --- |
| Keep-or-return check for a rented machine | [steppe/accept.py](steppe/accept.py), [steppe/accept_runtime.py](steppe/accept_runtime.py) |
| Provider check and comparison | [steppe/check.py](steppe/check.py) |
| Commitment, sealed sampling, detection maths | [steppe/audit.py](steppe/audit.py) |
| Agreement statistics across runs | [steppe/study.py](steppe/study.py) |
| CUDA worker, FP32-score attention, acceptance check | [worker/](worker/) |
| Operator pilot kit (preflight, bounded run, offline verify) | [pilot/](pilot/), [docs/pilot/](docs/pilot/) |
| Durable checkpoints, receipts, planner | [steppe/engine.py](steppe/engine.py), [steppe/planner.py](steppe/planner.py) |
| Map of the code | [ARCHITECTURE.md](ARCHITECTURE.md) |

## Evidence

The recorded example is Qwen2.5-1.5B-Instruct on 100 public Banking77 requests, on one rented NVIDIA RTX 2000 Ada. The pinned FP16 model files were recreated byte for byte on that machine; all 5 hashes matched. Everything in this table is measured.

| Run | Valid answers | Agreement with reference | Accuracy vs dataset labels |
| --- | ---: | ---: | ---: |
| First GPU run, FP16 eager attention | 0 / 100 | 0 / 100 | 0% |
| 8 runs after the fix (4 direct, 4 through the durable runner) | 100 / 100 each | 100 / 100 each | 91% each |
| Reference: Apple M2, MLX, the same FP16 files | 100 / 100 | n/a | 91% |

- **The failure.** In FP16 eager attention, Q·Kᵀ was computed before scaling. A diagnostic on synthetic input found scores up to 262,995, against FP16's limit of 65,504. Computing attention scores in FP32 fixed it, with the weights unchanged.
- **Recovery.** A checkpoint replay recovered 100 results with no new model calls.
- **Agreement and accuracy are different measurements.** Agreement says the GPU reproduced the reference. Accuracy says how often the model is right. The same 9 requests are wrong on both machines.

[Claims and evidence](docs/claims-and-evidence.md) links every number to its file and labels it measured, replayed, unit-tested or simulated. [evidence/README.md](evidence/README.md) indexes the evidence folders.

## Scope

- **Output agreement does not prove which model or hardware ran**, that answers are correct, or that anyone acted in bad faith. Disagreement can come from precision, kernels, batching, chat templates or quantization.
- **Short labels are a coarse signal.** Small numerical drift often leaves a label unchanged. Logprobs or long greedy generations are more sensitive.
- **100 requests on one GPU type.** Zero disagreements in 100 bounds the true rate at about 3% (95%). The 8 runs repeat one configuration.
- **The reference can be wrong too.** Here it shares the model's 9 errors.
- **Secondary parts are simulated or use a stand-in model.** `steppe deliver` runs end to end with a small regression classifier, and its language-model path is unit-tested with a stand-in model. Grid-aware scheduling is a [simulation](https://www.steppe.works/grid).
- **Next measurement.** 3,080 requests on one common open model across GPU types and inference providers, with repeats and a measured noise floor: the [study protocol](docs/study/protocol.md) and its [plan and budget](docs/study/plan.md).

## Contributing

- **GPU operators:** the [pilot guide](docs/pilot/) describes a free one-GPU evaluation. Your engineer runs it, nothing needs access to your systems, and results stay private unless you agree otherwise.
- **Engineers and researchers:** criticism of the method is welcome, especially on reference choice, sampling and what agreement can show. Open an [issue](https://github.com/Nomoo0603/steppe/issues).
- **Contact:** [steppe.works/about](https://www.steppe.works/about).

## License

Code is MIT ([LICENSE](LICENSE)). Banking77 is CC-BY-4.0 (PolyAI) and Qwen2.5-1.5B-Instruct is Apache-2.0; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The engineering log is [PLANS.md](PLANS.md), and earlier documents are in [docs/history/](docs/history/).
