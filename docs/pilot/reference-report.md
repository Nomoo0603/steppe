# Workload Reproducibility Report

| | |
| --- | --- |
| Site | Reference run: one rented NVIDIA RTX 2000 Ada (Runpod, EU region) |
| Status | Reference report (demonstration of the format; not an operator evaluation) |
| Date | 2026-11-30 |
| Workload | 100 public Banking77 test requests, 4 intents, greedy decoding, at most 4 new tokens |
| Model | Qwen2.5-1.5B-Instruct, FP16 derivative of `mlx-community/Qwen2.5-1.5B-Instruct-4bit` at revision `8b403126` |
| Reference | Apple M2, MLX, the same FP16 files, batch size 1 (91/100 accurate) |
| Hardware | NVIDIA RTX 2000 Ada Generation, 16380 MiB, 595.112.07 |

## Verdict per run

Acceptance rule, fixed before any run: ≥95% valid answers, ≤5% disagreement with the reference, accuracy ≥65% and within 3 points of the reference.

| Run | Runtime | Valid | Agreement with reference | Accuracy | Verdict |
| --- | --- | ---: | ---: | ---: | --- |
| fp16-eager | NVIDIA RTX 2000 Ada Generation, float16, native attention, torch 2.8.0+cu128 | 0/100 | 0/100 | 0% | REJECT: valid answers ≥ 95%; disagreement with reference ≤ 5%; accuracy ≥ 65%; accuracy within 3 points of reference |
| fp32-scores#0 | NVIDIA RTX 2000 Ada Generation, float16, eager_fp32_scores_v1, torch 2.8.0+cu128 | 100/100 | 100/100 | 91% | ACCEPT |
| fp32-scores#1 | NVIDIA RTX 2000 Ada Generation, float16, eager_fp32_scores_v1, torch 2.8.0+cu128 | 100/100 | 100/100 | 91% | ACCEPT |
| fp32-scores#2 | NVIDIA RTX 2000 Ada Generation, float16, eager_fp32_scores_v1, torch 2.8.0+cu128 | 100/100 | 100/100 | 91% | ACCEPT |
| fp32-scores#3 | NVIDIA RTX 2000 Ada Generation, float16, eager_fp32_scores_v1, torch 2.8.0+cu128 | 100/100 | 100/100 | 91% | ACCEPT |
| fp32-scores#4 | NVIDIA RTX 2000 Ada Generation, float16, eager_fp32_scores_v1, torch 2.8.0+cu128 | 100/100 | 100/100 | 91% | ACCEPT |
| fp32-scores#5 | NVIDIA RTX 2000 Ada Generation, float16, eager_fp32_scores_v1, torch 2.8.0+cu128 | 100/100 | 100/100 | 91% | ACCEPT |
| fp32-scores#6 | NVIDIA RTX 2000 Ada Generation, float16, eager_fp32_scores_v1, torch 2.8.0+cu128 | 100/100 | 100/100 | 91% | ACCEPT |
| fp32-scores#7 | NVIDIA RTX 2000 Ada Generation, float16, eager_fp32_scores_v1, torch 2.8.0+cu128 | 100/100 | 100/100 | 91% | ACCEPT |

## Repeat stability

- fp32-scores: 8 repeats; 0 of 100 items changed label between repeats (95% CI 0.0%–3.7%).

## How to read this

- **Agreement** says whether this hardware and software reproduced the reference answers. **Accuracy** says how often the model is right. They are different: the reference itself is wrong on some requests.
- **ACCEPT** means the run met the fixed rule on these 100 requests. Zero disagreements in 100 bounds the true disagreement rate only at about 3% (95%).
- A **REJECT** says the output differed; it does not say why. Precision, attention kernel, batching, drivers or a damaged model file can each cause it. The runtime column and the package list help narrow it down.
- This report does not establish which model or hardware ran, and says nothing about other workloads, long-form generation or security.

## Re-check it

```sh
python3 -m steppe agreement --truth banking77-4 --reference reference \
  reference=evidence/milestone3/local-fp16.json \
  fp16-eager=evidence/milestone3/nvidia-reference/raw/reference/run-0.json \
  fp32-scores#0=evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-0.json \
  fp32-scores#1=evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-1.json \
  fp32-scores#2=evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-2.json \
  fp32-scores#3=evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-3.json \
  fp32-scores#4=evidence/milestone3/nvidia-reference/raw/durable-cli/run-0/receipt.json \
  fp32-scores#5=evidence/milestone3/nvidia-reference/raw/durable-cli/run-1/receipt.json \
  fp32-scores#6=evidence/milestone3/nvidia-reference/raw/durable-cli/run-2/receipt.json \
  fp32-scores#7=evidence/milestone3/nvidia-reference/raw/durable-cli/run-3/receipt.json
```
