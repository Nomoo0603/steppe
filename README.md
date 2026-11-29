# STEPPE
Compute export and commercial delivery layer, starting with Mongolia.

This repository is an executable local engine baseline, not the finished application.
No cloud account, API key or third-party Python package is needed. Python 3.11+ is targeted; tested here on Python 3.14.7 / arm64.

```sh
python3 -m unittest discover -s tests -v
python3 -m steppe demo --out artifacts/my-run
python3 -m steppe verify artifacts/my-run/receipt.json
python3 -c "from steppe.engine import verify_bundle; assert verify_bundle('artifacts/my-run')"
```

The demo command explicitly approves one zero-charge local workload. It trains and serializes a small open-weight Naive Bayes classifier, performs actual inference, injects an interruption after two results, reopens SQLite, resumes remaining work, verifies acceptance and exports evidence.
Six synthetic held-out support-routing examples are distinct from six synthetic training examples. This is real learned inference on an intentionally tiny dataset, not a fake worker, pretrained LLM demonstration or production benchmark.

Start with PRODUCT.md, PLANS.md and RUNBOOK.md. See evidence/local-baseline/ for the executed run. Source provenance and competitive limitations are in RESEARCH.md. No website or remote repository has been published.
