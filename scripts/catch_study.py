"""Which checks catch which faults: the pinned model on CPU with injected faults.

Pre-registered in data/catch-study.json and docs/catch-study/preregistration.md. Every condition
runs in its own process, compares its outputs with the reference run R, and records four checks:
labels, first-token logprobs, a long greedy output and hashes of intermediate values.

Results are measured on a CPU with injected (synthetic) faults. They are not GPU benchmarks.
Output agreement is not model identity, hardware authenticity or correctness.

  python3 scripts/catch_study.py --model-dir DIR --run all     # every condition not yet saved
  python3 scripts/catch_study.py --summarize                  # evidence/catch-study/summary.json

The pure functions (checks, draws, bit flips, summary) need only the standard library; running a
condition needs torch 2.8.0 and transformers 4.57.1.
"""
import argparse
import hashlib
import json
import math
import os
import random
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'data/catch-study.json'
LOCK = ROOT / 'data/shared-model-lock.json'
REQUESTS = ROOT / 'data/banking77-evaluation.json'
OUT = ROOT / 'evidence/catch-study'
HIDDEN_LAYERS = (7, 14, 21, 28)
LONG_PROMPT = 'Rewrite this customer request as one short, formal sentence. Request: '
SYSTEM_FAULT = 'You are a helpful assistant.'
LOGPROB_TAU, LOGPROB_TAU_FINE = 0.1, 0.01
N_LAYERS, HIDDEN, BATCH = 28, 1536, 8


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def load_config():
    return json.loads(CONFIG.read_text())


def config_hash():
    return fingerprint(load_config())


# ---------- conditions ----------

def conditions(config):
    """Every run, in the order they are executed. R comes first; the others compare with it."""
    runs = [{'id': 'R', 'kind': 'reference'}]
    runs += [{'id': h['id'], 'kind': 'harmless'} for h in config['harmless']]
    runs += [{'id': f['id'], 'kind': 'fault', 'class': f['class']} for f in config['faults']]
    seeded = config['seeded_faults']
    for kind in seeded['kinds']:
        for seed in seeded['seeds']:
            runs.append({'id': '%s-s%d' % (kind['id'], seed), 'kind': 'fault', 'class': kind['class'],
                         'seeded': kind['id'], 'seed': seed, 'bit': kind['bit']})
    return runs


# ---------- seeded draws (stdlib RNG, so the draws are reproducible without numpy) ----------

def weight_inventory():
    """(name, rows, cols) for the 196 decoder linear weights of Qwen2.5-1.5B, in a fixed order."""
    shapes = {'self_attn.q_proj': (1536, 1536), 'self_attn.k_proj': (256, 1536), 'self_attn.v_proj': (256, 1536),
              'self_attn.o_proj': (1536, 1536), 'mlp.gate_proj': (8960, 1536), 'mlp.up_proj': (8960, 1536),
              'mlp.down_proj': (1536, 8960)}
    return [('model.layers.%d.%s.weight' % (layer, name), r, c)
            for layer in range(N_LAYERS) for name, (r, c) in shapes.items()]


def draw_weight_flip(seed, inventory=None):
    inventory = inventory or weight_inventory()
    total = sum(r * c for _, r, c in inventory)
    index = random.Random(seed).randrange(total)
    for name, r, c in inventory:
        if index < r * c:
            return {'tensor': name, 'row': index // c, 'col': index % c}
        index -= r * c
    raise AssertionError('unreachable')


def draw_activation_flip(seed, requests=100):
    rng = random.Random(seed)
    return {'layer': rng.randrange(N_LAYERS), 'request': rng.randrange(requests),
            'position_from_end': rng.randrange(1, 17), 'dim': rng.randrange(HIDDEN)}


def flip_fp16(value_bits, bit):
    """Flip one bit of an FP16 value given as its 16-bit integer pattern."""
    if not 0 <= bit < 16:
        raise ValueError('FP16 has 16 bits')
    return (value_bits ^ (1 << bit)) & 0xFFFF


def fp16_value(bits):
    return struct.unpack('<e', struct.pack('<H', bits))[0]


# ---------- the four checks (pure functions over saved run records) ----------

def parse_label(raw, labels):
    raw = raw.strip()
    return labels[int(raw) - 1] if raw in ('1', '2', '3', '4') else None


def check_labels(ref, run, ids):
    differing = [i for i in ids if run[i]['label'] is None or run[i]['label'] != ref[i]['label']]
    return {'alarm': bool(differing), 'differing': len(differing), 'compared': len(ids)}


def check_logprobs(ref, run, ids, tau=LOGPROB_TAU, fine=LOGPROB_TAU_FINE):
    worst, nonfinite = 0.0, 0
    for i in ids:
        for a, b in zip(ref[i]['logprobs'], run[i]['logprobs']):
            if b is None or not math.isfinite(b):
                nonfinite += 1
                continue
            worst = max(worst, abs(a - b))
    return {'alarm': nonfinite > 0 or worst > tau, 'alarm_fine': nonfinite > 0 or worst > fine,
            'max_abs_diff': worst, 'nonfinite': nonfinite, 'compared': len(ids)}


def check_long(ref, run, ids):
    differing, first = 0, []
    for i in ids:
        a, b = ref[i]['long_tokens'], run[i]['long_tokens']
        if a != b:
            differing += 1
            first.append(next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))))
    return {'alarm': differing > 0, 'differing': differing, 'compared': len(ids),
            'mean_first_divergence': (sum(first) / len(first)) if first else None}


def check_hashes(ref, run, ids):
    differing = sum(1 for i in ids if ref[i]['hidden_sha256'] != run[i]['hidden_sha256'])
    return {'alarm': differing > 0, 'differing': differing, 'compared': len(ids)}


def evaluate(ref, run, ids):
    return {'C1-labels': check_labels(ref, run, ids), 'C2-logprobs': check_logprobs(ref, run, ids),
            'C3-long-output': check_long(ref, run, ids), 'C4-hashes': check_hashes(ref, run, ids)}


CHECKS = ('C1-labels', 'C2-logprobs', 'C3-long-output', 'C4-hashes')


def summarize(config, saved):
    """saved: {run_id: payload}. Returns catch rates, false alarms and per-run verdicts."""
    ref = {r['id']: r for r in saved['R']['records']}
    rows, missing = [], []
    for c in conditions(config)[1:]:
        payload = saved.get(c['id'])
        if payload is None:
            missing.append(c['id'])
            continue
        run = {r['id']: r for r in payload['records']}
        ids = sorted(run, key=lambda x: int(x.split('-')[1]))
        verdict = evaluate(ref, run, ids)
        rows.append({'id': c['id'], 'kind': c['kind'], 'class': c.get('class'), 'seeded': c.get('seeded'),
                     'labels_changed': verdict['C1-labels']['differing'], 'compared': len(ids),
                     'checks': verdict, 'injection': payload.get('injection')})
    faults = [r for r in rows if r['kind'] == 'fault']
    harmless = [r for r in rows if r['kind'] == 'harmless']

    def rate(group, check, key='alarm'):
        return {'alarms': sum(1 for r in group if r['checks'][check][key]), 'trials': len(group)}

    classes = sorted({r['class'] for r in faults})
    table = {}
    for check in CHECKS:
        entry = {'catch': rate(faults, check), 'false_alarm': rate(harmless, check),
                 'catch_by_class': {k: rate([r for r in faults if r['class'] == k], check) for k in classes},
                 'catch_when_labels_changed': rate([r for r in faults if r['labels_changed']], check),
                 'catch_when_labels_unchanged': rate([r for r in faults if not r['labels_changed']], check)}
        if check == 'C2-logprobs':
            entry['catch_fine'] = rate(faults, check, 'alarm_fine')
            entry['false_alarm_fine'] = rate(harmless, check, 'alarm_fine')
        table[check] = entry
    return {'config_sha256': fingerprint(config), 'missing_runs': missing, 'checks': table,
            'timing': saved['R'].get('timing'), 'runs': rows,
            'label': config['claim_label'],
            'scope': 'Output agreement is not model identity, hardware authenticity or correctness.'}


# ---------- model verification ----------

def sha256_file(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            value.update(block)
    return value.hexdigest()


def verify_model(directory):
    lock = json.loads(LOCK.read_text())
    root = Path(directory).resolve()
    for name, expected in lock['files'].items():
        path = root / name
        if not path.is_file() or sha256_file(path) != expected:
            raise SystemExit('Pinned file mismatch: %s. The study stops; no other checkpoint is used.' % name)
    return lock


# ---------- running one condition (torch) ----------

def request_rows(lock):
    rows = json.loads(REQUESTS.read_text())
    if fingerprint(rows) != lock['dataset_hash']:
        raise SystemExit('Request set differs from the pinned dataset hash')
    return rows


def batches(n, size):
    return [list(range(start, min(start + size, n))) for start in range(0, n, size)]


def quantize_symmetric(weight, bits, group=None):
    """Round-trip a 2-D weight through symmetric integer quantization, per row or per row-group."""
    import torch
    qmax = 2 ** (bits - 1) - 1
    w = weight.float()
    shaped = w if group is None else w.reshape(w.shape[0], -1, group)
    scale = shaped.abs().amax(dim=-1, keepdim=True).clamp(min=1e-12) / qmax
    restored = (shaped / scale).round().clamp(-qmax - 1, qmax) * scale
    return restored.reshape(w.shape).to(weight.dtype)


def apply_weight_fault(model, condition):
    import torch
    cid = condition['id']
    note = None
    if cid in ('F7-int8', 'F8-int4'):
        bits, group = (8, None) if cid == 'F7-int8' else (4, 128)
        with torch.no_grad():
            for layer in model.model.layers:
                for module in (layer.self_attn.q_proj, layer.self_attn.k_proj, layer.self_attn.v_proj, layer.self_attn.o_proj,
                               layer.mlp.gate_proj, layer.mlp.up_proj, layer.mlp.down_proj):
                    module.weight.copy_(quantize_symmetric(module.weight, bits, group))
        note = {'quantized': '%d-bit symmetric, %s' % (bits, 'per output channel' if group is None else 'groups of %d' % group)}
    elif cid == 'F9-swap-layers':
        layers = model.model.layers
        layers[13].mlp, layers[14].mlp = layers[14].mlp, layers[13].mlp
        note = {'swapped': 'mlp of layers 13 and 14'}
    elif condition.get('seeded', '').startswith(('B1', 'B2')):
        target = draw_weight_flip(condition['seed'])
        weight = dict(model.named_parameters())[target['tensor']]
        if weight.dtype != torch.float16:
            raise SystemExit('Weight bit flips are defined on FP16 storage')
        with torch.no_grad():
            bits = weight.data.view(torch.int16)
            old = int(bits[target['row'], target['col']].item()) & 0xFFFF
            new = flip_fp16(old, condition['bit'])
            bits[target['row'], target['col']] = struct.unpack('<h', struct.pack('<H', new))[0]
        note = dict(target, bit=condition['bit'], before=fp16_value(old), after=fp16_value(new))
    return note


class ActivationFlip:
    """Flip one FP16 bit of the residual stream after one decoder layer, during prefill only."""

    def __init__(self, model, target, row, bit):
        self.target, self.row, self.bit, self.applied = target, row, bit, []
        self.handle = model.model.layers[target['layer']].register_forward_hook(self.hook)

    def hook(self, module, args, output):
        import torch
        hidden = output[0] if isinstance(output, tuple) else output
        if hidden.shape[1] == 1:  # decoding step, not prefill
            return output
        pos = hidden.shape[1] - self.target['position_from_end']
        bits = hidden.view(torch.int16)
        old = int(bits[self.row, pos, self.target['dim']].item()) & 0xFFFF
        new = flip_fp16(old, self.bit)
        bits[self.row, pos, self.target['dim']] = struct.unpack('<h', struct.pack('<H', new))[0]
        self.applied.append({'before': fp16_value(old), 'after': fp16_value(new), 'seq_len': int(hidden.shape[1])})
        return output

    def remove(self):
        self.handle.remove()


def load(directory, condition, lock):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from transformers.models.qwen2 import modeling_qwen2
    sys.path.insert(0, str(ROOT / 'worker'))
    from safe_attention import eager_fp32_scores
    cid = condition['id']
    torch.set_num_threads(1 if cid == 'H3-threads1' else 4)
    if cid != 'F1-fp16-eager':
        modeling_qwen2.eager_attention_forward = eager_fp32_scores
    dtype = {'H4-fp32': torch.float32, 'F2-bf16': torch.bfloat16}.get(cid, torch.float16)
    extra = {'rope_theta': 10000.0} if cid == 'F6-rope-theta' else {}
    model = AutoModelForCausalLM.from_pretrained(directory, local_files_only=True, trust_remote_code=False, torch_dtype=dtype,
                                                 attn_implementation='sdpa' if cid == 'H5-sdpa' else 'eager', **extra).eval()
    tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True, trust_remote_code=False,
                                              padding_side='left', extra_special_tokens={})
    template = json.loads((ROOT / 'worker/source-tokenizer-config.json').read_text())['chat_template']
    if tokenizer.chat_template is not None and tokenizer.chat_template != template:
        raise SystemExit('Unpinned chat template differs from source')
    tokenizer.chat_template = template
    tokenizer.pad_token = tokenizer.eos_token
    return model, tokenizer


def prompt_text(tokenizer, condition, content):
    if condition['id'] == 'F3-no-template':
        return content
    messages = [{'role': 'user', 'content': content}]
    if condition['id'] == 'F4-system-prompt':
        messages.insert(0, {'role': 'system', 'content': SYSTEM_FAULT})
    return tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)


def generate(model, tokenizer, condition, texts, max_new_tokens, logits=False, hidden=False):
    import torch
    encoded = tokenizer(texts, return_tensors='pt', padding=True)
    mask = torch.ones_like(encoded['input_ids']) if condition['id'] == 'F5-no-mask' else encoded['attention_mask']
    with torch.inference_mode():
        out = model.generate(input_ids=encoded['input_ids'], attention_mask=mask, max_new_tokens=max_new_tokens,
                             do_sample=False, pad_token_id=tokenizer.eos_token_id,
                             use_cache=condition['id'] != 'H6-nocache', return_dict_in_generate=True,
                             output_logits=logits, output_hidden_states=hidden)
    return encoded, out


def run_condition(directory, condition, config):
    import torch
    lock = verify_model(directory)
    rows = request_rows(lock)
    model, tokenizer = load(directory, condition, lock)
    injection = apply_weight_fault(model, condition)
    digits = [tokenizer.convert_tokens_to_ids(d) for d in ('1', '2', '3', '4')]
    eos = tokenizer.eos_token_id
    size = 1 if condition['id'] == 'H2-batch1' else BATCH
    groups = batches(len(rows), size)
    flip = None
    if condition.get('seeded', '').startswith(('B3', 'B4')):
        target = draw_activation_flip(condition['seed'], len(rows))
        groups = [g for g in groups if target['request'] in g]
        flip = ActivationFlip(model, target, groups[0].index(target['request']), condition['bit'])
        injection = dict(target, bit=condition['bit'])
    records, timing = {}, {'answers': 0.0, 'answers_with_logits': 0.0, 'answers_with_logits_and_hidden': 0.0, 'long': 0.0, 'hashing': 0.0}
    if condition['id'] == 'R':  # one untimed warm-up batch before the timing ladder
        generate(model, tokenizer, condition, [prompt_text(tokenizer, condition, lock['prompt'] + rows[i]['text']) for i in groups[0]], 4)
    for group in groups:
        texts = [prompt_text(tokenizer, condition, lock['prompt'] + rows[i]['text']) for i in group]
        if condition['id'] == 'R':  # timing ladder, measured on the reference only
            t = time.perf_counter(); generate(model, tokenizer, condition, texts, 4); timing['answers'] += time.perf_counter() - t
            t = time.perf_counter(); generate(model, tokenizer, condition, texts, 4, logits=True); timing['answers_with_logits'] += time.perf_counter() - t
        t = time.perf_counter()
        encoded, out = generate(model, tokenizer, condition, texts, 4, logits=True, hidden=True)
        timing['answers_with_logits_and_hidden'] += time.perf_counter() - t
        start = encoded['input_ids'].shape[1]
        first = torch.log_softmax(out.logits[0].float(), dim=-1)
        prefill = out.hidden_states[0]
        t = time.perf_counter()
        for row, i in enumerate(group):
            ids = out.sequences[row, start:].tolist()
            ids = ids[:next((k + 1 for k, v in enumerate(ids) if v == eos), len(ids))]
            raw = tokenizer.decode(ids, skip_special_tokens=True).strip()
            hashes = [hashlib.sha256(prefill[layer][row, -1].to(torch.float16).contiguous().numpy().tobytes()).hexdigest()
                      for layer in HIDDEN_LAYERS]
            records[rows[i]['id']] = {'id': rows[i]['id'], 'raw': raw, 'label': parse_label(raw, lock['labels']),
                                      'answer_tokens': ids,
                                      'logprobs': [float(first[row, d]) if math.isfinite(float(first[row, d])) else None for d in digits],
                                      'hidden_sha256': hashlib.sha256(''.join(hashes).encode()).hexdigest(),
                                      'hidden_sha256_by_layer': hashes}
        timing['hashing'] += time.perf_counter() - t
        long_texts = [prompt_text(tokenizer, condition, LONG_PROMPT + rows[i]['text']) for i in group]
        t = time.perf_counter()
        encoded, out = generate(model, tokenizer, condition, long_texts, 32)
        timing['long'] += time.perf_counter() - t
        start = encoded['input_ids'].shape[1]
        for row, i in enumerate(group):
            ids = out.sequences[row, start:].tolist()
            records[rows[i]['id']]['long_tokens'] = ids[:next((k + 1 for k, v in enumerate(ids) if v == eos), len(ids))]
            records[rows[i]['id']]['long_text'] = tokenizer.decode(records[rows[i]['id']]['long_tokens'], skip_special_tokens=True)
    if flip:
        flip.remove()
        injection['applied'] = flip.applied
        if not flip.applied:
            raise SystemExit('Activation flip never fired')
    return {'condition': condition, 'config_sha256': fingerprint(config), 'artifact_hash': lock['artifact_hash'],
            'injection': injection, 'records': [records[k] for k in sorted(records, key=lambda x: int(x.split('-')[1]))],
            'timing': timing, 'environment': {'torch': torch.__version__, 'threads': torch.get_num_threads(),
                                              'transformers': __import__('transformers').__version__,
                                              'python': sys.version.split()[0], 'device': 'cpu'}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--model-dir')
    parser.add_argument('--run', help="'all', or one condition id")
    parser.add_argument('--summarize', action='store_true')
    parser.add_argument('--out', default=str(OUT))
    args = parser.parse_args()
    config = load_config()
    expected = (ROOT / 'docs/catch-study/preregistration.md').read_text()
    if fingerprint(config) not in expected:
        raise SystemExit('data/catch-study.json differs from the pre-registered hash in docs/catch-study/preregistration.md')
    out = Path(args.out)
    raw = out / 'raw'
    if args.run:
        if not args.model_dir:
            raise SystemExit('--model-dir is required to run')
        raw.mkdir(parents=True, exist_ok=True)
        todo = [c for c in conditions(config) if args.run in ('all', c['id'])]
        if not todo:
            raise SystemExit('Unknown condition: ' + args.run)
        for c in todo:
            path = raw / (c['id'] + '.json')
            if path.exists():
                continue
            if args.run == 'all':  # one process per condition, so faults and global patches cannot leak
                subprocess.run([sys.executable, __file__, '--model-dir', args.model_dir, '--run', c['id'], '--out', str(out)], check=True)
                continue
            began = time.perf_counter()
            payload = run_condition(args.model_dir, c, config)
            payload['wall_seconds'] = time.perf_counter() - began
            tmp = path.with_suffix('.partial')
            tmp.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + '\n')
            tmp.replace(path)
            print('saved', path.name, '%.0fs' % payload['wall_seconds'], flush=True)
    if args.summarize:
        saved = {p.stem: json.loads(p.read_text()) for p in sorted(raw.glob('*.json'))}
        if 'R' not in saved:
            raise SystemExit('No reference run saved yet')
        summary = summarize(config, saved)
        (out / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n')
        for check, entry in summary['checks'].items():
            print('%-15s catch %d/%d  false alarms %d/%d' % (check, entry['catch']['alarms'], entry['catch']['trials'],
                                                             entry['false_alarm']['alarms'], entry['false_alarm']['trials']))


if __name__ == '__main__':
    main()
