"""First independent GPU reference only; no Serverless/optimizer comparison.

Reuses the frozen handler, with one process-cold and three process-warm runs.
Completed repetitions survive interruption; an in-flight repetition may rerun.
"""
import argparse
import json
import math
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path
from handler import handler, load_manifest, fingerprint

ROOT = Path(__file__).resolve().parents[1]


def assess(output, rows, reference, manifest):
    runtime = output.get('runtime', {})
    if (runtime.get('device') != 'cuda' or not runtime.get('gpu') or
            runtime.get('precision') != 'float16' or runtime.get('cuda_runtime') != '12.8' or
            not runtime.get('torch', '').startswith('2.8.0') or
            runtime.get('artifact_hash') != manifest['artifact_hash']):
        raise ValueError('Matching real CUDA runtime metadata required; no CPU substitution')
    results = output.get('results', [])
    truth = {r['id']: r for r in rows}
    local = {r['id']: r for r in reference['results']}
    if len(results) != len(truth) or len({r['id'] for r in results}) != len(results) or {r['id'] for r in results} != set(truth):
        raise ValueError('Duplicate/missing/unexpected result IDs')
    for row in results:
        raw = row['raw'].strip()
        expected = manifest['labels'][int(raw) - 1] if raw in ('1', '2', '3', '4') else None
        if row['label'] != expected:
            raise ValueError('Invalid raw output/label mapping')
        for key in ('input_tokens', 'output_tokens'):
            if type(row.get(key)) is not int or row[key] < 0:
                raise ValueError('Invalid token measurement')
        if row['input_tokens'] != local[row['id']]['input_tokens']:
            raise ValueError('Prompt/tokenizer token count differs from pinned reference')
    for key in ('input_tokens', 'output_tokens'):
        if output.get(key) != sum(r[key] for r in results):
            raise ValueError('Token totals disagree')
    for key in ('handler_total_seconds', 'warm_inference_seconds'):
        if type(output.get(key)) not in (int, float) or not math.isfinite(output[key]) or output[key] < 0:
            raise ValueError('Invalid duration')
    accuracy = sum(r['label'] == truth[r['id']]['label'] for r in results) / len(rows)
    valid = sum(r['label'] is not None for r in results) / len(rows)
    disagreement = sum(r['label'] != local[r['id']]['label'] for r in results) / len(rows)
    return {'accuracy': accuracy, 'valid_fraction': valid, 'disagreement_vs_local_fp16': disagreement,
            'accepted': accuracy >= .65 and valid >= .95 and abs(accuracy - reference['accuracy']) <= .03 + 1e-12 and disagreement <= .05}


def atomic(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False) + '\n')
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if platform.system() != 'Linux' or os.environ.get('STEPPE_REMOTE_EXECUTE') != '1' or os.environ.get('STEPPE_ALLOW_CPU'):
        raise SystemExit('Requires authorized remote execution; CPU compatibility mode forbidden')
    manifest = load_manifest()
    rows = json.loads((ROOT / 'data/banking77-evaluation.json').read_text())
    reference_bundle = json.loads((ROOT / 'evidence/milestone3/local-fp16.json').read_text())
    reference = reference_bundle['payload']
    if fingerprint(rows) != manifest['dataset_hash'] or fingerprint(reference) != reference_bundle['sha256'] or reference['artifact_hash'] != manifest['artifact_hash']:
        raise ValueError('Dataset/reference integrity mismatch')
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if (out / 'receipt.json').exists():
        raise ValueError('Completed bundle is immutable; independently verify it instead')
    observations = []
    began = time.perf_counter()
    started = datetime.now(timezone.utc).isoformat()
    for repetition in range(4):
        path = out / f'run-{repetition}.json'
        if path.exists():
            saved = json.loads(path.read_text())
            if fingerprint(saved['payload']) != saved['sha256'] or saved['payload']['dataset_hash'] != manifest['dataset_hash']:
                raise ValueError('Checkpoint integrity/dataset mismatch')
            record = saved['payload']
        else:
            phase_start = time.perf_counter()
            output = handler({'input': {'items': [{'id': r['id'], 'text': r['text']} for r in rows],
                                        'artifact_hash': manifest['artifact_hash'], 'batch_size': 8}})
            record = {'repetition': repetition, 'dataset_hash': manifest['dataset_hash'],
                      'phase': 'process_cold' if output['cold_start_in_handler'] else 'process_warm',
                      'wrapper_seconds': time.perf_counter() - phase_start, 'output': output}
            atomic(path, {'payload': record, 'sha256': fingerprint(record)})
        expected_phase = 'process_cold' if record['output']['cold_start_in_handler'] else 'process_warm'
        if record.get('repetition') != repetition or record.get('phase') != expected_phase:
            raise ValueError('Checkpoint repetition/phase mismatch')
        quality = assess(record['output'], rows, reference, manifest)
        observations.append({**record, 'quality': quality})
        if not quality['accepted']:
            raise ValueError('Quality/equivalence rejected; outputs retained, no later repetitions')
    payload = {'version': 1, 'kind': 'pod_independent_reference', 'artifact_hash': manifest['artifact_hash'],
               'dataset_hash': manifest['dataset_hash'], 'started': started,
               'finished': datetime.now(timezone.utc).isoformat(), 'invocation_seconds': time.perf_counter() - began,
               'observations': observations, 'actual_provider_cost_usd': None,
               'technical_accepted': True, 'commercial_acceptance': None,
               'limitations': ['No Serverless, native queue or optimizer advantage validated',
                              'Process cold does not include Pod provisioning, dependency setup or asset download; record those separately',
                              'Repetitions checkpointed; process restart causes another measured cold phase, not a warm sample',
                              'GPU metadata is worker-reported, not remote attestation; billing and cleanup require separate evidence',
                              '100 public four-intent examples are engineering validation only']}
    atomic(out / 'receipt.json', {'payload': payload, 'sha256': fingerprint(payload)})
    print(json.dumps({'technical_accepted': True, 'repetitions': 4, 'actual_cost_usd': None}))


if __name__ == '__main__':
    main()
