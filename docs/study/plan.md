# Study plan: one workload across four GPU types and four inference providers

**Paused on 29 December 2026.** The owner paused this study in favour of two steps that come first: measuring which checks catch which faults, for free on a CPU ([docs/catch-study/](../catch-study/)), and a plan-only census of rented GPUs ([docs/census/plan.md](../census/plan.md)). This page is kept unchanged below so the study can resume.

**Status: planned. Nothing here has run, and nothing here is authorized.** Paid API calls, GPU rental and publishing named results each need the owner's explicit approval of a budget. This page plans the run; it does not approve it.

The protocol behind it is [protocol.md](protocol.md). The machine-readable plan, with every price, source and run name, is [data/study-plan.json](../../data/study-plan.json).

## Why

Steppe's recorded example is 100 requests on one GPU type. That shows the check catches a silent failure. It does not show how answers behave across hardware and providers, or what a normal amount of disagreement looks like. This study measures both on one common open model, with repeats, so that later checks have a measured noise floor to compare against.

## What runs

| | GPU tier | Provider tier |
| --- | --- | --- |
| Model | Llama-3.1-8B-Instruct, the same weights on every GPU, checked by file hash | The same model name, served by each provider |
| Where | Rented pods: RTX 4090, L40S, A100 80GB PCIe, H100 PCIe | DeepInfra, Groq, Amazon Bedrock and a fourth provider (CoreWeave or Together), each pinned through OpenRouter with fallbacks off |
| Runtime | Held fixed: Transformers, BF16 weights, SDPA attention, greedy decoding | Each provider's own, not visible from outside |
| Workload | Banking77, 77 intents, 3,080 test requests ([lock](../../data/expanded-workload-lock.json)), frozen prompt and system message | The same |
| Repeats | 3 passes at batch 1 and 1 pass at batch 8 per GPU type | 5 passes per provider, on different days and times |

**Reference.** The first batch-1 pass on the A100 in BF16 (`a100-bf16#0`). Every other run is compared with it.

**Noise floors.** A difference counts only if it is larger than all of these:
- **Precision:** the reference in BF16 against the same A100 in FP32 (TF32 off).
- **Same machine, repeated:** answers that change across the 3 passes on one pod.
- **Two machines of the same type:** a second RTX 4090 pod against the first.
- **Batch size:** batch 8 against batch 1 on each GPU type.

**One model for both tiers.** The protocol's Tier A keeps the Qwen2.5-1.5B artifact for operator-run pilots. This plan also runs Tier B's model on rented GPUs, so GPU types and providers are compared with a single reference.

## Before any spend

None of these cost money. Each must be done, and committed, before a paid call or a GPU rental.

1. **Licence.** Accept the Llama 3.1 Community License for the gated weights on Hugging Face (an action on the owner's account), and add the licence notice to [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md).
2. **Weight lock.** Record the SHA-256 of every model file in a new lock file. Each pod checks every file before it runs and stops on any mismatch. No substitute checkpoint is ever used.
3. **Study runner.** A new, versioned runner for the 8B model: BF16 or FP32, SDPA, batch 1 or 8, writing outputs that `steppe agreement` reads. It lives in a new folder because `worker/` is preserved byte for byte. It is unit-tested on CPU with a stand-in model first.
4. **Calibration workload.** A `steppe check` workload for the 154 training rows, so provider smoke tests never touch test rows.
5. **Token count.** Measure the prompt with the Llama tokenizer and update the estimate in the plan file (800 input tokens per request is assumed below).
6. **Pre-registration.** Freeze the prompt, system message, reference hashes, run names, metrics and the analysis command before the first paid call.

## Order of work

1. **A100 (reference pod).** Check the weight hashes. Calibrate the prompt on the 154 training rows only, then freeze it. Run the reference: 3 passes in BF16 at batch 1, 1 at batch 8 and 1 in FP32.
2. **Other GPU types.** RTX 4090, L40S and H100: 3 passes at batch 1 and 1 at batch 8 each. Then 1 pass on a second RTX 4090 pod.
3. **Providers.** First a smoke test on the 154 training rows for each provider. Then 5 passes each over the 3,080 test requests, spread across days, with `--system`, `--logprobs 5` where supported and `--route-provider`.
4. **Analysis.** One command over every saved run:
   ```sh
   python3 -m steppe agreement --truth banking77-77 --reference 'a100-bf16#0' --json evidence/study/agreement.json \
     'a100-bf16#0=...' 'a100-bf16#1=...' 'a100-fp32=...' 'deepinfra#0=...' ...
   ```
5. **Results page.** `python3 scripts/study_plan.py page --agreement evidence/study/agreement.json` writes the page outside `site/`.
6. **Before publishing.** Tell each named provider and share their results with them first. Publishing needs the owner's approval.

**Stop rules.** Stop the run and record why if any model file hash differs, if spend reaches the cap, or if a smoke test returns mostly invalid answers. A failed run is kept as evidence, labelled, and not retried with changed settings until the change is recorded.

## Budget

Prices were read from public pages on 28 December 2026. They change often, so re-check them before approval. Where two figures conflicted, the higher one is budgeted. Every provider is budgeted at $0.25 per million tokens, above every listed price, to cover price changes and routing fees. Each provider receives 15,554 requests: 5 passes of 3,080 plus the 154-row smoke test.

| GPU time (Runpod) | Hours | Rate per hour | Cost |
| --- | ---: | ---: | ---: |
| RTX 4090, 3 passes at batch 1 and 1 at batch 8 | 2.0 | $0.89 | $1.78 |
| Second RTX 4090 machine, 1 pass (between-machine floor) | 1.5 | $0.89 | $1.33 |
| L40S, 3 passes at batch 1 and 1 at batch 8 | 2.0 | $1.09 | $2.18 |
| A100 80GB PCIe: prompt calibration on the 154 training rows, the FP32 reference, then 3 passes at batch 1 and 1 at batch 8 | 3.5 | $2.09 | $7.32 |
| H100 PCIe, 3 passes at batch 1 and 1 at batch 8 | 2.0 | $2.89 | $5.78 |
| Container and volume disk for all pods | | | $1.00 |
| **GPU subtotal** | **11.0** | | **$19.39** |

| Inference provider | Listed price per million tokens, in / out | At listed price | Budgeted at $0.25 per million |
| --- | ---: | ---: | ---: |
| DeepInfra | $0.02 / $0.04 | $0.25 | $3.13 |
| Groq | $0.05 / $0.08 | $0.63 | $3.13 |
| Amazon Bedrock | $0.22 / $0.22 | $2.76 | $3.13 |
| Fourth provider (Together listing) | $0.18 / $0.18 | $2.26 | $3.13 |
| **Provider subtotal** | | | **$12.54** |

| Total | Amount |
| --- | ---: |
| Budgeted: GPU time plus providers at $0.25 per million | $31.93 |
| With a 50% margin for reruns and price changes | $47.89 |
| **Proposed hard cap** | **$50.00** |
| For comparison, at the listed prices | $25.29 |

**Sources.**
- GPU rates are Runpod Secure Cloud prices: RTX 4090 from [aliteq](https://aliteq.com/runpod-review); L40S and A100 from [Runpod's GPU comparison](https://www.runpod.io/articles/comparison/choosing-gpus); H100 from [cloudgpuhub](https://cloudgpuhub.com/pricing/runpod-pricing/). Runpod's own [GPU page](https://www.runpod.io/product/cloud-gpus) lists some lower "from" prices, and its Community Cloud is cheaper again. Billing is per second.
- Provider prices for Llama 3.1 8B: DeepInfra and Groq from [Artificial Analysis](https://artificialanalysis.ai/models/llama-3-1-instruct-8b/providers); Amazon Bedrock from [Bifrost's Bedrock calculator](https://www.getmaxim.ai/bifrost/llm-cost-calculator/provider/bedrock/model/meta.llama3-1-8b-instruct-v1-0); the fourth provider uses Together's listing on [pricepertoken](https://pricepertoken.com/pricing-page/model/meta-llama-llama-3.1-8b-instruct), which may be out of date. Which providers [OpenRouter](https://openrouter.ai/meta-llama/llama-3.1-8b-instruct) lists for the model changes over time; check it on the day.
- Minimum credit top-ups can make the cash paid out larger than the spend. Unused credit stays in the account.

The tables are generated from [data/study-plan.json](../../data/study-plan.json) by `python3 scripts/study_plan.py budget`, and a test checks that this page matches.

## The results page

`python3 scripts/study_plan.py page` renders the page that would show the results. Every result cell is read from the JSON that `steppe agreement --json` writes. Until that file exists, every result cell reads "Not run". The page is written outside `site/` and is not linked from the website; publishing it needs approval.

## What the results can and cannot show

- **Agreement is not identity.** Matching answers do not prove which model, precision or hardware served them.
- **Agreement is not correctness.** Accuracy against the dataset labels is reported separately.
- **Short labels are a coarse signal.** Small numerical drift often leaves a label unchanged. Logprobs are recorded where providers return them.
- **A difference is a difference.** It does not say whether hardware, kernels, quantization or templates caused it, or that anyone acted in bad faith.
- **Groq serves from its own chips, not GPUs,** and the other providers do not say what hardware they use. The provider tier compares services, not hardware.
