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

- **KEEP:** the works, hardware and answers checks ran and passed, and speed passed or was not judged. When speed was not judged, the sentence says so.
- **RETURN:** a check ran and failed in a way that points at the machine.
- **CAN'T TELL:** a check could not run, or the cause is unclear. KEEP is never given when a check did not run, or when only part of the workload ran (`--limit`).

Every verdict comes with one plain sentence saying why.

## The four checks, reported separately

| Check | Question | How | Passes when |
| --- | --- | --- | --- |
| Works | Can it compute at all? | CUDA starts, a matrix multiply is finite and matches the same multiply on the CPU, and the pinned model loads with every file hash matching | All three hold |
| Hardware | Is it what was advertised? | GPU name, memory, SM count and compute capability from PyTorch (and `nvidia-smi` where present), compared with `--advertised` | The exact model and variant match: an RTX 4090 D, an RTX 4090 Laptop GPU or an RTX 4070 Ti does not pass for an RTX 4090 or RTX 4070. Memory size, memory type and vendor words are ignored. A form factor (PCIe, SXM, NVL) is compared only when the listing names one. Without `--advertised`: CAN'T TELL. |
| Speed | Does it run at the expected speed? | Requests a second on the pinned workload, plus the GPU's power limit against its default where `nvidia-smi` reports both | At least half of the expected speed, and no lowered power limit. The expected speed comes from `--expected-rps` or from Steppe's own measured runs (`data/accept-speeds.json`). With neither, speed is **not judged**: the machine can still be kept, the sentence says speed was not judged, and the measured speed is recorded. A lowered power limit still gives RETURN. |
| Answers | Are the answers right? | The pinned workload (Qwen2.5-1.5B FP16, 100 Banking77 requests) compared with the trusted reference | At most 4 of 100 labels differ, an allowance chosen from a borrowed honest rate ([honest-differences.md](../honest-differences.md)), and all 100 requests ran. Labels were chosen from the catch study (below). |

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

"Wrong" means more differing labels than the allowance of 4.

- **Wrong as configured, right under the safe runtime:** a software setting. The machine is not blamed, and the sentence names the setting.
- **Wrong under the safe runtime too:** it runs once more. If the repeat is also over the allowance, the verdict is RETURN, because the machine computes differently from the reference. If the repeat is within it, the verdict is RETURN for an intermittent fault: an honest supplier goes over the allowance on fewer than 1% of runs.
- **The driver or CUDA build cannot run the image:** CAN'T TELL, stated as a software mismatch, not a bad machine. An existing tool, gpubox, also avoids blaming the machine for this.

## Receipt

A JSON file a buyer can attach to a support ticket and anyone can re-check:

- **It contains:** the verdict and each check's result; GPU model, memory, SM count, driver and CUDA versions; the advertised listing and any expected speed given; the matrix-multiply and model-hash results; the allowance for honest differences with its rate, source and both errors; the hashes of the model, workload and reference; every answer (the workload is public); a Merkle root over the answers (`steppe/audit.py`); tool version and timings. A SHA-256 over the canonical JSON seals it.
- **It never contains:** hostnames, IP addresses, serial numbers or UUIDs, user names, paths, keys, or a buyer's own prompts and answers. Those are represented by hashes only.
- **Re-check:** `python3 -m steppe accept-verify RECEIPT` recomputes everything the receipt itself determines: the seal, the Merkle root, the answers against the public reference, the allowance from the stated rate, the hardware check from the recorded device and listing, the speed check from the recorded speed, the works check from the recorded results, and the verdict and sentence from the checks. Any mismatch fails. The seal is a plain hash, not a signature, so whoever edits a receipt can reseal it; recomputing is what catches an edited verdict.
- **What it cannot re-check:** that the answers came from that machine, the device name, memory and driver the machine reported, the matrix-multiply result and model hashes as reported, and the speed and timings. Software alone cannot prove hardware. `accept-verify` prints these under "Only claimed" and never prints a bare "verified". A CPU receipt relabelled as a GPU fails when its recorded speed or listing no longer fits; a careful forger who edits every field consistently is caught by none of this, which is why those fields are listed as claimed.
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

After the fixes, an accept-2 healthy run on a different 4-core CPU gave KEEP with speed not judged, because Steppe's measured speed is for the earlier CPU model, in 98 s ([evidence/accept-2/](../../evidence/accept-2/)).

A wrong answer costs a second run of the workload, under the safe runtime, so those paths take about twice as long. An earlier healthy run took 110 s. These are CPU times, not GPU benchmarks. On the November GPU, 100 warm requests took 2.2 s, so a GPU run should be far inside the target; model loading on a GPU was not timed. That is an expectation until it is measured on a GPU.

## Fixed after review (accept-2)

A review reproduced five faults in the first version. Each was reproduced, given a failing test first, then fixed (unit-tested with a fake machine):

| Fault in accept-1 | Fix in accept-2 |
| --- | --- |
| A healthy RTX 4090, H100 or B300 got CAN'T TELL, because Steppe has a measured speed for one GPU type only and `--expected-rps` is optional | Speed is "not judged" when no expected speed exists; the machine can be kept, and the sentence says speed was not judged |
| A RETURN receipt edited to KEEP and resealed passed `accept-verify` | `accept-verify` recomputes the verdict and every check it can from the recorded facts and answers, and fails on any mismatch |
| A CPU receipt relabelled as a B300 passed `accept-verify` | The relabelled receipt now fails on its speed and listing, and the output lists what was re-checked and what is only claimed |
| "RTX 4090" accepted a 4090 Laptop GPU and a 4090 D; "RTX 4070" accepted a 4070 Ti | The exact model and variant must match |
| `--limit 1` could give KEEP | A partial run never gives KEEP; wrong answers on part of the workload can still give RETURN |
| Found while fixing: a RETURN edited to "a software setting gave the wrong answers" could not be recomputed, because the safe-runtime rerun's answers were not kept | The receipt keeps the safe rerun's answers, and `accept-verify` recomputes that the setting, not the machine, gave the wrong answers |

The accept-1 receipts in `evidence/accept/` are kept as recorded. They still pass `accept-verify`, which says which checks it could not recompute because those receipts predate the fields. The replay of the November run under accept-2 is in `evidence/accept-2/`.

## What has been tested, and what has not

- **Recorded end to end, on a CPU, with the real pinned model (accept-1, before the fixes):** a healthy run (KEEP), a planted weight bit flip (RETURN, wrong under the safe runtime and the same on a repeat), and the November FP16 setting (KEEP, with the setting named instead of the machine blamed). Every receipt verifies.
- **Recorded with accept-2, on a CPU, with the real pinned model:** one healthy run, KEEP with speed not judged. Its receipt passes `accept-verify` with every check recomputed.
- **Replayed:** the recorded November GPU outputs, through the same decision code. The wrong answers are put down to the FP16 setting. The verdict is CAN'T TELL because November did not record the matrix-multiply check.
- **Unit-tested with a fake machine (`tests/test_accept.py`, 41 tests):** no GPU, a failed or mismatched matrix multiply, a model hash mismatch, mislabelled hardware, too little memory, too slow, a lowered power limit, repeatable wrong answers, intermittent wrong answers, the buyer's prompts, tampered, forged and relabelled receipts, the five review faults above, the honest-difference allowance, and identifiers kept out of receipts. These show how `accept` decides, not how often it is right on real machines.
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
