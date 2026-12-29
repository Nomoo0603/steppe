# `steppe accept`: design note

**Status: built and tested on a CPU. Nothing here has run on a rented GPU, and nothing here is authorized to spend, rent, publish or collect data.** The recorded runs use the real pinned model on a CPU, some with planted (synthetic) faults, and say so.

## Use

```bash
python3 -m steppe accept --advertised "RTX 4090 24GB" --model-dir /models/steppe-fp16
```

It prints the four checks and a verdict, writes `steppe-receipt.json`, and exits 0 for KEEP, 2 for RETURN and 3 for CAN'T TELL. Anyone can re-check a receipt:

```bash
python3 -m steppe accept-verify steppe-receipt.json
```

The model files must match every pinned hash. `scripts/rebuild_pinned_model.py` rebuilds them on any CPU from the pinned 4-bit source.

## What it is for

You have just rented an NVIDIA machine. Run one command on it, with no account. In a few minutes it tells you whether to keep it:

- **KEEP:** all four checks ran and passed.
- **RETURN:** a check ran and failed in a way that points at the machine.
- **CAN'T TELL:** a check could not run, or the cause is unclear. KEEP is never given when a check did not run.

Every verdict comes with one plain sentence saying why.

## The four checks, reported separately

| Check | Question | How | Passes when |
| --- | --- | --- | --- |
| Works | Can it compute at all? | CUDA starts, a matrix multiply is finite and matches the same multiply on the CPU, and the pinned model loads with every file hash matching | All three hold |
| Hardware | Is it what was advertised? | GPU name, memory, SM count and compute capability from PyTorch (and `nvidia-smi` where present), compared with `--advertised` | They match. Without `--advertised`: CAN'T TELL. |
| Speed | Does it run at the expected speed? | Requests a second on the pinned workload, plus the GPU's power limit against its default where `nvidia-smi` reports both | At least half of the expected speed, and no lowered power limit. The expected speed comes from `--expected-rps` or from Steppe's own measured runs (`data/accept-speeds.json`). With neither: CAN'T TELL. |
| Answers | Are the answers right? | The pinned workload (Qwen2.5-1.5B FP16, 100 Banking77 requests) compared with the trusted reference | Every label matches the reference. Chosen from the catch study (below). |

**Which answer check, decided by the catch study.** The [catch study](../catch-study/results.md) (CPU, injected faults, pre-registered) compared four checks on 49 faults and 6 harmless differences:

| Check | Faults caught | False alarms |
| --- | --- | --- |
| Labels | 18 of 49 | 0 of 6 |
| First-token logprobs, 0.1 nats | 26 of 49 | 0 of 6 |
| Long output | 29 of 49 | 3 of 6 |
| Intermediate hashes | 45 of 49 | 2 of 6 |

`accept` compares a rented machine with a reference recorded on other hardware, so a check that alarms on harmless arithmetic changes would return healthy machines. Long outputs and hashes did exactly that, so they do not decide a verdict. Labels decide. They raised no false alarm, and the CPU reference agrees with the November GPU run on 100 of 100 labels. Logprobs caught 8 more faults with no false alarm on one CPU, but the November GPU reference has no logprobs, and the harmless gap across hardware is unmeasured. The threshold stays empty (`logprob_tau: null` in `data/accept-reference.json`) until a GPU reference with logprobs exists. So `accept` catches faults that change an answer. It misses faults that leave every answer the same, such as most single mantissa bit flips in the study.

## Machine fault or software setting

The November incident is the test case. FP16 eager attention made a healthy GPU return `!!!!` for every request. A tool that blamed the GPU would have been wrong.

When the answers are wrong, `accept` runs the same workload again under Steppe's pinned safe runtime (runtime contract v2: FP32 attention scores):

- **Wrong as configured, right under the safe runtime:** a software setting. The machine is not blamed, and the sentence names the setting.
- **Wrong under the safe runtime too:** it runs once more. If the result repeats, the verdict is RETURN, because the machine computes differently from the reference. If it does not repeat, the verdict is RETURN for an intermittent fault.
- **The driver or CUDA build cannot run the image:** CAN'T TELL, stated as a software mismatch, not a bad machine. An existing tool, gpubox, also avoids blaming the machine for this.

## Receipt

A JSON file a buyer can attach to a support ticket and anyone can re-check:

- **It contains:** the verdict and each check's result; GPU model, memory, SM count, driver and CUDA versions; the hashes of the model, workload and reference; every answer (the workload is public); a Merkle root over the answers (`steppe/audit.py`); tool version and timings. A SHA-256 over the canonical JSON seals it.
- **It never contains:** hostnames, IP addresses, serial numbers or UUIDs, user names, paths, keys, or a buyer's own prompts and answers. Those are represented by hashes only.
- **Re-check:** `python3 -m steppe accept-verify RECEIPT` recomputes the seal, the Merkle root and the answer comparison from the receipt and the public reference.
- **Limits:** a receipt shows what the tool saw. It does not prove the machine was not swapped afterwards, and it does not entitle anyone to a refund.

## Buyers' own prompts

`--prompts FILE --prompt-reference FILE` runs the buyer's prompts (a JSON list of strings) under the pinned safe runtime and compares each answer, as trimmed text, with the answer the buyer trusts. The prompts and answers stay on the machine; the receipt holds only their hashes and the count that matched. A mismatch on the buyer's prompts gives CAN'T TELL, not RETURN, because the cause is unknown.

## Time

The target is under 5 minutes after the model download. Measured on a 4-core x86 CPU, from the start of the command to the verdict, with the real pinned model loaded from disk ([evidence/accept/](../../evidence/accept/)):

| Run | Verdict | Seconds |
| --- | --- | --- |
| Healthy | KEEP | 100 |
| Planted weight bit flip (synthetic) | RETURN | 201 |
| FP16 eager attention, the November setting | KEEP, with the setting named | 190 |

A wrong answer costs a second run of the workload, under the safe runtime, so those paths take about twice as long. An earlier healthy run took 110 s. These are CPU times, not GPU benchmarks. On the November GPU, 100 warm requests took 2.2 s, so a GPU run should be far inside the target; model loading on a GPU was not timed. That is an expectation until it is measured on a GPU.

## What has been tested, and what has not

- **Recorded end to end, on a CPU, with the real pinned model:** a healthy run (KEEP), a planted weight bit flip (RETURN, wrong under the safe runtime and the same on a repeat), and the November FP16 setting (KEEP, with the setting named instead of the machine blamed). Every receipt verifies.
- **Replayed:** the recorded November GPU outputs, through the same decision code. The wrong answers are put down to the FP16 setting. The verdict is CAN'T TELL because November did not record the matrix-multiply check.
- **Unit-tested with a fake machine (`tests/test_accept.py`, 26 tests):** no GPU, a failed or mismatched matrix multiply, a model hash mismatch, mislabelled hardware, too little memory, too slow, a lowered power limit, repeatable wrong answers, intermittent wrong answers, the buyer's prompts, tampered and forged receipts, and identifiers kept out of receipts. These show how `accept` decides, not how often it is right on real machines.
- **Not tested on a real model or machine:** the int4, intermittent, slow and no-GPU planted faults; any NVIDIA GPU; `nvidia-smi` and power limits; drivers that cannot run the image; buyer prompts with a real model; speed expectations for any GPU but the RTX 2000 Ada.
- **Catch rate and false alarms on real rented machines:** unknown. The catch study measured the answer checks on a CPU with injected faults; the census plan is how the field rate would be measured.

## Prior art, checked before building

- **Hardware and health checks** for rented GPUs already exist: [gpubox](https://github.com/tridao/gpubox) (GPU model, count, VRAM and an idle check), [gpu-rental-kit](https://github.com/TysonTranThai/gpu-rental-kit), and a GPU provider's published hardware-against-listing check with a matrix multiply.
- **Signed, replayable acceptance evidence** for rented clusters exists in [gpu-sentinel](https://github.com/Sievehouse/gpu-sentinel) (pre-alpha, tested on synthetic data).
- **A training-step hash per card** against references exists in card-check (gated, evaluation only).
- **Not found:** a tool that runs a real model workload on a rented machine, compares its answers with a trusted reference, and separates a software setting from a machine fault. That is the part `accept` adds.

## Later, design only

- **A public reliability record:** opt-in receipt upload, the schema, defences against fake or cherry-picked submissions, and sample sizes shown with uncertainty before any provider is named. See [public-record.md](public-record.md). Nothing collects data or goes live.
- **The census** in [docs/census/plan.md](../census/plan.md) now runs `accept` on every machine, starting with a 20-machine first stage capped at $5.

Output agreement is not model identity, hardware authenticity or correctness.
