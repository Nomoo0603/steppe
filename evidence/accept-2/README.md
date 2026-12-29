# `steppe accept` receipts, version accept-2

Receipts written after the five review fixes described in [docs/accept/design.md](../../docs/accept/design.md#fixed-after-review-accept-2). The accept-1 receipts in [../accept/](../accept/) are kept as they were recorded, and still pass `accept-verify`.

| File | What it is | Label |
| --- | --- | --- |
| `cpu-healthy.json` | The real pinned model on a 4-core x86 CPU (a different CPU model from the accept-1 runs), the safe runtime, no fault. 100 of 100 labels matched. Steppe has a measured speed only for the earlier CPU, so speed was not judged and the machine was kept with that said. 98 seconds from start to verdict (1.16 requests a second). | Measured on CPU; not a GPU benchmark |
| `replayed-november-fp16.json` | The recorded November NVIDIA RTX 2000 Ada outputs run through accept-2: the failed FP16 run as configured, and the safe-runtime run as the rerun. The wrong answers are put down to the FP16 setting. The verdict is CAN'T TELL because November did not record the matrix-multiply check. The receipt now carries the advertised listing, the recorded works facts and the honest-difference allowance with both of its errors. Written by `scripts/accept_replay_november.py`; `tests/test_accept.py` rebuilds it and compares. | Replayed; not a new measurement |

Re-check any receipt:

```bash
python3 -m steppe accept-verify evidence/accept-2/replayed-november-fp16.json
```

It prints what it re-checked, what it could not, and what is only claimed. Output agreement is not model identity, hardware authenticity or correctness.
