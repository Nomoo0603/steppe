# Base pinned. Local Linux ARM smoke-tested; NVIDIA/CUDA execution remains unverified.
FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1
RUN useradd --create-home --uid 10001 worker
WORKDIR /app
COPY worker/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY worker/handler.py /app/handler.py
COPY worker/safe_attention.py worker/source-tokenizer-config.json /app/
COPY data/shared-model-lock.json /app/shared-model-lock.json
USER worker
ENV HF_HOME=/home/worker/models TOKENIZERS_PARALLELISM=false
CMD ["python", "-u", "/app/handler.py"]
