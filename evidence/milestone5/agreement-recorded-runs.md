# Agreement across the recorded real runs

All runs below are real executions saved in this repository (100 Banking77 requests, 4 intents). Regenerate with:

```sh
python3 -m steppe agreement --truth banking77-4 --reference m2-mlx-fp16 \
  m2-mlx-4bit=evidence/milestone2/llm-baseline/outputs.json \
  m2-mlx-4bit-recheck=evidence/milestone2/fresh-checkout/outputs.json \
  m2-mlx-fp16=evidence/milestone3/local-fp16.json \
  rtx2000-fp32scores#0=evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-0.json \
  rtx2000-fp32scores#1=evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-1.json \
  rtx2000-fp32scores#2=evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-2.json \
  rtx2000-fp32scores#3=evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-3.json \
  rtx2000-fp32scores#4=evidence/milestone3/nvidia-reference/raw/durable-cli/run-0/receipt.json \
  rtx2000-fp32scores#5=evidence/milestone3/nvidia-reference/raw/durable-cli/run-1/receipt.json \
  rtx2000-fp32scores#6=evidence/milestone3/nvidia-reference/raw/durable-cli/run-2/receipt.json \
  rtx2000-fp32scores#7=evidence/milestone3/nvidia-reference/raw/durable-cli/run-3/receipt.json \
  rtx2000-fp16-eager=evidence/milestone3/nvidia-reference/raw/reference/run-0.json
```

- **m2-mlx-4bit**, **m2-mlx-4bit-recheck**: Apple M2, MLX, the pinned 4-bit model, batch size 1 (Milestone 2 run and its fresh-checkout rerun).
- **m2-mlx-fp16**: Apple M2, MLX, the dense FP16 derivative, batch size 1 (the reference).
- **rtx2000-fp32scores#0-7**: NVIDIA RTX 2000 Ada, Transformers, FP16 weights with FP32 attention scores, batch size 8 (4 direct and 4 durable-runner repeats).
- **rtx2000-fp16-eager**: the same GPU with native FP16 eager attention (the silent failure).

Three healthy runtime configurations agree on every item. This is 100 short labels on one GPU type: it shows the fix holds there, and bounds disagreement only at a few percent.

| Run | Valid | Accuracy (95% CI) | Agreement with m2-mlx-fp16 (95% CI) |
| --- | ---: | ---: | ---: |
| m2-mlx-4bit | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| m2-mlx-4bit-recheck | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| m2-mlx-fp16 | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| rtx2000-fp32scores#0 | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| rtx2000-fp32scores#1 | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| rtx2000-fp32scores#2 | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| rtx2000-fp32scores#3 | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| rtx2000-fp32scores#4 | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| rtx2000-fp32scores#5 | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| rtx2000-fp32scores#6 | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| rtx2000-fp32scores#7 | 100/100 | 91/100 (83.8%–95.2%) | 100/100 (96.3%–100.0%) |
| rtx2000-fp16-eager | 0/100 | 0/100 (0.0%–3.7%) | 0/100 (0.0%–3.7%) |

| Configuration | Repeats | Items that changed between repeats (95% CI) |
| --- | ---: | ---: |
| rtx2000-fp32scores | 8 | 0/100 (0.0%–3.7%) |

Pairs that disagree on at least one item: 11 of 66.

| Run A | Run B | Disagree (95% CI) | McNemar p (accuracy) |
| --- | --- | ---: | ---: |
| m2-mlx-4bit | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| m2-mlx-4bit-recheck | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| m2-mlx-fp16 | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| rtx2000-fp32scores#0 | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| rtx2000-fp32scores#1 | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| rtx2000-fp32scores#2 | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| rtx2000-fp32scores#3 | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| rtx2000-fp32scores#4 | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| rtx2000-fp32scores#5 | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| rtx2000-fp32scores#6 | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
| rtx2000-fp32scores#7 | rtx2000-fp16-eager | 100/100 (96.3%–100.0%) | 8.08e-28 |
