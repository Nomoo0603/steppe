"""Retained entry point; the resource-unsafe local image route is retired."""
raise SystemExit(
    'Local model-inclusive CUDA packaging is disabled by the resource contract. '
    'Use the prebuilt remote Pod route in docs/milestone3/REMOTE-SETUP.md. '
    'No Docker operation, model export or upload was performed.'
)
