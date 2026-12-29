# Third-party materials

STEPPE source code: MIT, subject to LICENSE. Upstream materials are excluded from the toy-fixture CC0 dedication.

- Qwen2.5-1.5B-Instruct MLX 4-bit source: https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit/tree/8b403126fc14f14cfc99bb4cfa72ecbc129ea677, Apache-2.0 as declared by its model card. The shared dense FP16 artifact is a dequantized derivative of that quantized checkpoint, with no training. Retain the source card and applicable upstream license/notice files with any separately authorized model distribution. We have not uploaded a derivative.
- Banking77: PolyAI-LDN/task-specific-datasets, https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data, CC-BY-4.0 (https://creativecommons.org/licenses/by/4.0/). Cite Iñigo Casanueva et al., *Efficient Intent Detection with Dual Sentence Encoders* (2020). The engineering subset selects the first25 official test examples from each of four predetermined classes and converts them to JSON. The expanded77-class data is prepared, not evaluated. See data/llm-lock.json for attribution, selection and hashes.
- Website fonts in `site/fonts/`: Archivo (copyright 2020 The Archivo Project Authors, https://github.com/Omnibus-Type/Archivo) and JetBrains Mono (copyright 2020 The JetBrains Mono Project Authors, https://github.com/JetBrains/JetBrainsMono), both under the SIL Open Font License 1.1. The licence texts are in `site/fonts/OFL-Archivo.txt` and `site/fonts/OFL-JetBrainsMono.txt`. The files are Latin subsets as served by Google Fonts.
- Runpod's prebuilt container and all runtime dependencies retain their own licenses. Do not redistribute containers/model files based only on STEPPE's MIT license.

Private code/data transfer to an approved GPU worker is distinct from public distribution. No public publication is authorized.

## Transformers eager attention adaptation
worker/safe_attention.py adapts the Qwen2 eager attention function from Hugging Face Transformers v4.57.1 (Apache-2.0), copyright Hugging Face Inc. and the Qwen team. Source: https://github.com/huggingface/transformers/blob/v4.57.1/src/transformers/models/qwen2/modeling_qwen2.py . The change computes attention scores in FP32 before softmax to avoid FP16 overflow; tensor weights and model artifacts are unchanged. Upstream license: https://github.com/huggingface/transformers/blob/v4.57.1/LICENSE . This attribution does not imply endorsement.
