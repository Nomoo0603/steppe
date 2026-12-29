# One-GPU reproducibility evaluation

**In 30 seconds.**
- Your engineer runs a small, public AI workload on one of your NVIDIA GPUs.
- Steppe compares the answers with a trusted reference and gives you a **Workload Reproducibility Report**.
- It is free. Nobody gets access to your systems or credentials, and only public data is used.
- Nothing about you is published unless you agree in writing.
- Expect about an hour of an engineer's attended time; the GPU itself is busy for only minutes.

No operator has run this yet. The first evaluation would be the first one. <!-- site:omit -->

## Why it might be useful to you

- **For your customers:** evidence that your GPU stack reproduces a known reference on a standard workload, on your own hardware, recorded with hashes anyone can check.
- **For your team:** an early check for silent numerical problems. The same model and files returned 100 invalid answers on a rented NVIDIA GPU, with no error ([incident report](../fp16-attention-incident.md)).
- **For later:** a baseline to repeat after driver, CUDA or hardware changes.

## Mongolia

Mongolia is the proposed first deployment. In August 2026 the government signed memoranda for a proposed package of roughly 863 MW of data-centre and related infrastructure. New sites there will need to show buyers abroad what their hardware produces, and this evaluation is one way to do it. Figures and sources are in [docs/mongolia.md](../mongolia.md).

The grid is short at winter evening peaks. A [simulation](https://www.steppe.works/grid) shows batch work pausing for those hours and still finishing on time. It uses a synthetic workload and rule-based peak windows, not real dispatch data.

## What runs

| | |
| --- | --- |
| Model | Qwen2.5-1.5B-Instruct, a pinned FP16 derivative. It is recreated on your machine from the public `mlx-community/Qwen2.5-1.5B-Instruct-4bit` at revision `8b403126` and accepted only if all five file hashes match. |
| Data | 100 public Banking77 customer-support requests (CC-BY-4.0). No customer data. |
| Settings | Greedy decoding, at most 4 new tokens, batch size 8, attention scores in FP32 (runtime contract version 2) |
| Runs | One cold and three warm runs through the direct handler. The same again through Steppe's durable runner. Then one replay of a completed checkpoint. |
| Acceptance rule, fixed in advance | At least 95% valid answers, at most 5% disagreement with the reference, accuracy at least 65% and within 3 points of the reference |

## Requirements

| | |
| --- | --- |
| Operating system | Linux x86-64, as a non-root user or container |
| GPU | One NVIDIA GPU with 16 GB or more. Peak use on the reference run was about 3.2 GB. |
| Driver and runtime | A driver that supports CUDA 12.8. PyTorch 2.8.0+cu128 in the base Python 3.12 environment. |
| Memory and disk | At least 24 GB host RAM, and at least 12 GiB free RAM and disk before conversion. A 50 GB disk was enough on the reference run. |
| Network | Outbound HTTPS to PyPI and Hugging Face during setup only. If your policy forbids that, the files can be staged on an approved host and copied in. No inbound access is needed. |
| Time | Measured on the reference GPU, with a fast connection: about 35 s installing dependencies, 2 s converting, 8.5 s for a cold run and 2.2 s per warm run. Downloads and your own review add to this. Plan on about an hour of attended time. These are estimates for a new machine. |

## Who does what

**Your engineer:**
1. Inspects the kit: 30 files, about 160 KB, built with `python3 scripts/package_provider_kit.py --out kit.tar`. It is source code and a manifest of SHA-256 hashes, and nothing in it runs automatically.
2. Records approval in a local file. Copy `pilot/authorization.example.json`, set an execution limit of 30–900 seconds, and, for your own hardware, set a zero price with `sponsored_slot_confirmed: true`. The file stays with you.
3. Runs the setup and the three commands below, then reviews the outputs.
4. Sends me the results folder, or keeps it and sends only the report.

**I:**
- Prepare the kit for your environment and answer questions.
- Generate the report and show it to you before anyone else sees it.
- I never need remote access, credentials or an account on your systems.

```sh
# Setup, from the extracted kit, as described in docs/pilot/engineering-appendix.md
python3 -m venv .convert
.convert/bin/python -m pip install --no-cache-dir --only-binary=:all: -r worker/requirements-convert.txt
timeout 900s env STEPPE_REMOTE_PREPARE=1 .convert/bin/python worker/materialize_shared.py --root "$PWD/assets"
python3 -m venv --system-site-packages .runtime
.runtime/bin/python -m pip install --no-cache-dir --only-binary=:all: -r worker/requirements-pod.txt

# Check, run, verify
mkdir preflight-output
.runtime/bin/python pilot/preflight.py --model "$PWD/assets/steppe-fp16" --out "$PWD/preflight-output" > preflight-review.json
.runtime/bin/python pilot/run.py --authorization "$PWD/operator-approval.json" --model "$PWD/assets/steppe-fp16" --out "$PWD/results-new"
python3 pilot/verify.py "$PWD/results-new" > verified-delivery.json
```

The runner stops at the first failed check and starts no further phase. It bounds only its own processes; your engineer stays in control of the machine.

## Information

**Collected:**
- The answers to the 100 public requests and their timings.
- GPU model, driver, CUDA and library versions.
- The installed package list.

**Not collected:** hostnames, IP addresses, account identifiers, customer data or credentials. The preflight records none of these.

**Private by default.** The report and results belong to you. I will name your organisation, or publish anything, only with your written consent. You can also agree to an anonymous mention such as "a data centre in Mongolia".

## What you get

- A Workload Reproducibility Report: see [the reference report](reference-report.md) for the format, built from the rented-GPU run.
- The raw answers and the hashes that tie them to the model, data and settings.
- The commands to recompute everything yourself, with no GPU needed for that step.

## How to read the result

- **ACCEPT** means your stack reproduced the reference on these 100 requests under the fixed rule.
- **REJECT** means it did not. Precision, attention kernel, batching, drivers or a damaged file can each cause that, and the runtime details help narrow it down. A REJECT is something to investigate, not a judgment on your infrastructure.
- **What it does not show:** which model or hardware ran, performance under load, behaviour on other workloads or long-form generation, or anything about security.

## Contact

Use the contact details at [steppe.works/about](https://www.steppe.works/about), or open an issue at [github.com/Nomoo0603/steppe](https://github.com/Nomoo0603/steppe/issues).
