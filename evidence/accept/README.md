# `steppe accept` runs

Receipts written by `steppe accept` on 29 December 2026. None of these ran on a GPU. Each receipt is sealed; check one with `python3 -m steppe accept-verify FILE`.

| File | What ran | Verdict | Label |
| --- | --- | --- | --- |
| `cpu-healthy.json` | The real pinned model on a 4-core x86 CPU, the safe runtime, no fault. 100 seconds from start to verdict. | KEEP | Measured on CPU |
| `cpu-planted-bitflip.json` | The same, with one weight bit flipped on purpose (`--plant weight-bitflip`: bit 14 of one element in layer 2's MLP down-projection). Every answer was wrong under the safe runtime, and the same on a repeat. 201 seconds. | RETURN | Measured on CPU; the fault is synthetic |
| `cpu-fp16-setting.json` | The same machine with no fault, run with FP16 eager attention (`--runtime fp16-eager`), the November setting. Every answer was `!!!!`; under the safe runtime every answer matched. The setting is named and the machine is kept. 190 seconds. | KEEP, with the setting named | Measured on CPU |
| `replayed-november-fp16.json` | The recorded November NVIDIA RTX 2000 Ada outputs, the failed FP16 run and a run under the safe runtime, fed through the same decision code by `scripts/accept_replay_november.py`. November did not record the matrix-multiply check. | CAN'T TELL | Replayed |

The speed in a CPU receipt is a CPU measurement, not a GPU benchmark. Output agreement is not model identity, hardware authenticity or correctness.
