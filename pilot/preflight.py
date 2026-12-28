"""Operator-run Linux check. No network, installation, model load or account IDs.

The only device allocation is a tiny finite-math CUDA probe. Not a benchmark.
Run with the isolated pinned inference environment after operator approval.
"""
import argparse
import importlib.metadata
import json
import platform
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'worker'))
from handler import load_manifest, verify_files


def check(model, output):
    if platform.system() != 'Linux':
        raise ValueError('Authorized isolated Linux host required; do not run on the Mac')
    if hasattr(__import__('os'), 'geteuid') and __import__('os').geteuid() == 0:
        raise ValueError('Use an operator-owned non-root account or isolated non-root container')
    output = Path(output)
    if not output.is_dir() or shutil.disk_usage(output).free < 1024**3:
        raise ValueError('Existing operator-owned output directory and >=1GiB free disk required')
    expected = {'torch': '2.8.0+cu128', 'transformers': '4.57.1', 'tokenizers': '0.22.2',
                'huggingface_hub': '0.36.2', 'safetensors': '0.8.0', 'numpy': '2.4.6'}
    actual = {name: importlib.metadata.version(name) for name in expected}
    if actual != expected:
        raise ValueError('Runtime differs from reference; agree a new common-runtime experiment before changes')
    manifest = load_manifest()
    verify_files(model, manifest)
    import torch
    if not torch.cuda.is_available() or torch.version.cuda != '12.8':
        raise ValueError('Real compatible CUDA12.8 runtime required; CPU substitution forbidden')
    device = torch.cuda.get_device_properties(0)
    if device.total_memory < 15 * 1024**3:
        raise ValueError('At least 16 GB of advertised VRAM is required for this protocol')
    # Advertised GPU names alone do not establish runtime compatibility.
    probe = torch.ones((8, 8), device='cuda', dtype=torch.float16)
    if not torch.isfinite(probe @ probe).all().item():
        raise ValueError('CUDA finite-math probe failed')
    torch.cuda.synchronize()
    return {'kind': 'operator_preflight_not_benchmark', 'platform': platform.system(),
            'architecture': platform.machine(), 'python': platform.python_version(),
            'packages': actual, 'gpu': device.name, 'gpu_visible_bytes': device.total_memory,
            'compute_capability': list(torch.cuda.get_device_capability(0)),
            'compiled_architectures': torch.cuda.get_arch_list(),
            'artifact_hash': manifest['artifact_hash'], 'artifact_files_verified': True,
            'finite_cuda_probe_passed': True, 'network_used_by_check': False,
            'limitations': ['One selected visible GPU; operator must record allocation, isolation and location separately',
                            'Preflight does not grant workload, cross-border or resale authorization']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(check(args.model, args.out), indent=2))
