# `steppe accept`: design note

**Status: design, being built. Nothing here has run on a rented GPU, and nothing here is authorized to spend, rent, publish or collect data.** Tests use a CPU and planted faults, and say so.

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
| Speed | Does it run at the expected speed? | Tokens per second on the pinned workload, plus the GPU's power limit against its default where `nvidia-smi` reports both | At least half of the expected speed, and no lowered power limit. The expected speed comes from `--expected` or from Steppe's own measured runs. With neither: CAN'T TELL. |
| Answers | Are the answers right? | The pinned workload (Qwen2.5-1.5B FP16, 100 Banking77 requests) compared with the trusted reference | Chosen from the catch study's results (below) |

**Which answer checks, decided by the catch study.** The study compares labels, first-token logprobs, a long greedy output and hidden-state hashes. `accept` uses the checks that catch the most planted faults without false alarms on harmless differences. Across different hardware, exact checks are expected to differ, so only checks that tolerate harmless differences can decide a verdict there. The choice is recorded with the study's numbers, and nothing is tuned on them.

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
- **Re-check:** `steppe accept verify RECEIPT` recomputes the seal, the Merkle root and the answer comparison from the receipt and the public reference.
- **Limits:** a receipt shows what the tool saw. It does not prove the machine was not swapped afterwards, and it does not entitle anyone to a refund.

## Buyers' own prompts

`--prompts FILE --reference FILE` runs the buyer's prompts and compares the answers with a reference the buyer trusts. The prompts and answers stay on the machine; the receipt holds only their hashes and the counts that agreed. This reuses the comparison in `steppe/check.py`.

## Time

The target is under 5 minutes after the model download. Measured on this CPU, the pinned workload takes about 7 minutes, and the measured time is reported as it is. On the November GPU, 100 warm requests took about 2.2 s, so a GPU run should be far inside the target. That is an expectation until it is measured on a GPU.

## Tests before any claim

- **Planted faults:** no GPU or CUDA failure; mislabelled hardware; slow (throttled); wrong answers from the machine (a weight bit flip, int4 weights); a software setting (FP16 eager attention); a mismatched driver.
- **Healthy runs.**
- **Where:** each verdict path is unit-tested with a tiny random model. Recorded end-to-end runs use the real pinned model on CPU: one healthy, one planted fault. Catch rate and false alarms are reported with counts, and the untested cases are listed. CPU runs are labelled CPU, never GPU.

## Prior art, checked before building

- **Hardware and health checks** for rented GPUs already exist: [gpubox](https://github.com/tridao/gpubox) (GPU model, count, VRAM and an idle check), [gpu-rental-kit](https://github.com/TysonTranThai/gpu-rental-kit), and a GPU provider's published hardware-against-listing check with a matrix multiply.
- **Signed, replayable acceptance evidence** for rented clusters exists in [gpu-sentinel](https://github.com/Sievehouse/gpu-sentinel) (pre-alpha, tested on synthetic data).
- **A training-step hash per card** against references exists in card-check (gated, evaluation only).
- **Not found:** a tool that runs a real model workload on a rented machine, compares its answers with a trusted reference, and separates a software setting from a machine fault. That is the part `accept` adds.

## Later, design only

- **A public reliability record:** opt-in receipt upload, the schema, defences against fake or cherry-picked submissions, and sample sizes shown with uncertainty before any provider is named. See [public-record.md](public-record.md). Nothing collects data or goes live.
- **The census** in [docs/census/plan.md](../census/plan.md) now runs `accept` on every machine, starting with a 20-machine first stage capped at $5.

Output agreement is not model identity, hardware authenticity or correctness.
