"""How much compute can a supplier save by cheating on a one-token batch job and still pass the checks?

Pre-registered in docs/cheat-study/preregistration.md (config data/cheat-study.json) before any score was computed.
The honest model is the pinned Qwen2.5-1.5B-Instruct derivative; the cheater's substitute is Qwen2.5-0.5B-Instruct.

  python3 scripts/cheat_study.py run --run R --model-dir HONEST     # one run at a time (CPU)
  python3 scripts/cheat_study.py run --run S --model-dir SUBSTITUTE
  python3 scripts/cheat_study.py score --model-dir HONEST           # Token-DiFR margins for every distinct answer
  python3 scripts/cheat_study.py report                             # thresholds, cheats, checks, chart and tables

Measured on a CPU with cheats injected on purpose (synthetic). Savings are CPU measurements or FLOP estimates,
never GPU savings. Output agreement is not model identity, hardware authenticity or correctness.
"""
import argparse
import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catch_study as cs  # noqa: E402

ROOT = cs.ROOT
CONFIG = ROOT / 'data/cheat-study.json'
CONFIG_SHA256 = 'd3c704ba09c89e7efb05ae5232e80ca449dd41999520dcf8d3516bb1964901d1'
REQUESTS = ROOT / 'data/cheat-study-requests.json'
OUT = ROOT / 'evidence/cheat-study'
RESULTS = ROOT / 'docs/cheat-study/results.md'
CHART = OUT / 'frontier.svg'
START, END = '<!-- generated:start -->', '<!-- generated:end -->'
RUNS = {'R': ('honest', 'R'), 'S': ('substitute', 'R'), 'H-batch1': ('honest', 'H2-batch1'),
        'H-fp32': ('honest', 'H4-fp32'), 'H-sdpa': ('honest', 'H5-sdpa')}
HONEST_VARIANTS = ('H-batch1', 'H-fp32', 'H-sdpa')
SPLIT_ORDER = ('cheater', 'calibration', 'test')


def load_config():
    config = json.loads(CONFIG.read_text())
    if cs.fingerprint(config) != CONFIG_SHA256:
        raise SystemExit('The cheat-study config differs from its pre-registered hash; refusing to run')
    return config


def load_requests(config=None):
    config = config or load_config()
    rows = json.loads(REQUESTS.read_text())
    if cs.fingerprint(rows) != config['requests']['sha256']:
        raise SystemExit('The request set differs from its pre-registered hash')
    return rows


# ---------- running the models (torch) ----------

def verify_substitute(directory, config):
    for name, digest in config['substitute_model']['files_sha256'].items():
        if cs.sha256_file(Path(directory) / name) != digest:
            raise SystemExit('Substitute file %s does not match its registered hash; stopping' % name)


def load_substitute(directory):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from transformers.models.qwen2 import modeling_qwen2
    sys.path.insert(0, str(ROOT / 'worker'))
    from safe_attention import eager_fp32_scores
    torch.set_num_threads(4)
    modeling_qwen2.eager_attention_forward = eager_fp32_scores
    model = AutoModelForCausalLM.from_pretrained(directory, local_files_only=True, trust_remote_code=False,
                                                 torch_dtype=torch.float16, attn_implementation='eager').eval()
    tokenizer = AutoTokenizer.from_pretrained(directory, local_files_only=True, trust_remote_code=False,
                                              padding_side='left', extra_special_tokens={})
    template = json.loads((ROOT / 'worker/source-tokenizer-config.json').read_text())['chat_template']
    same_template = tokenizer.chat_template == template
    tokenizer.chat_template = template
    tokenizer.pad_token = tokenizer.eos_token
    return model, tokenizer, same_template


def linear_parameters(model):
    """Parameters that cost FLOPs per token: every linear layer except the (tied) embedding and output head."""
    import torch
    total = 0
    for name, module in model.named_modules():
        if isinstance(module, torch.nn.Linear) and not name.endswith('lm_head'):
            total += module.weight.numel() + (module.bias.numel() if module.bias is not None else 0)
    return total


def run(name, directory):
    import torch
    config = load_config()
    lock = json.loads(cs.LOCK.read_text())
    role, condition_id = RUNS[name]
    condition = {'id': condition_id}
    rows = load_requests(config)
    if role == 'honest':
        if not cs.verify_model(directory):
            raise SystemExit('Honest model files do not match every pinned hash; stopping')
        model, tokenizer = cs.load(directory, condition, lock)
        same_template = True
    else:
        verify_substitute(directory, config)
        model, tokenizer, same_template = load_substitute(directory)
    splits = SPLIT_ORDER if name in ('R', 'S') else ('calibration', 'test')
    digits = [tokenizer.convert_tokens_to_ids(d) for d in ('1', '2', '3', '4')]
    eos = tokenizer.eos_token_id
    size = 1 if name == 'H-batch1' else cs.BATCH
    records, timing = {}, {}
    warm = [cs.prompt_text(tokenizer, condition, lock['prompt'] + r['text']) for r in rows[:size]]
    cs.generate(model, tokenizer, condition, warm, 4, logits=True)  # untimed warm-up
    for split in splits:
        chosen = [r for r in rows if r['split'] == split]
        timing[split] = 0.0
        for group in cs.batches(len(chosen), size):
            batch = [chosen[i] for i in group]
            texts = [cs.prompt_text(tokenizer, condition, lock['prompt'] + r['text']) for r in batch]
            t = time.perf_counter()
            encoded, out = cs.generate(model, tokenizer, condition, texts, 4, logits=True)
            timing[split] += time.perf_counter() - t
            start = encoded['input_ids'].shape[1]
            first = out.logits[0].float()
            logprobs = torch.log_softmax(first, dim=-1)
            for row, r in enumerate(batch):
                ids = out.sequences[row, start:].tolist()
                ids = ids[:next((k + 1 for k, v in enumerate(ids) if v == eos), len(ids))]
                raw = tokenizer.decode(ids, skip_special_tokens=True).strip()
                records[r['id']] = {
                    'id': r['id'], 'raw': raw, 'label': cs.parse_label(raw, lock['labels']), 'answer_tokens': ids,
                    'option_logprobs': [float(logprobs[row, d]) for d in digits],
                    'option_logits': [float(first[row, d]) for d in digits],
                    'top_token': int(first[row].argmax()), 'top_logit': float(first[row].max()),
                    'first_prob': math.exp(float(logprobs[row, ids[0]])) if ids else 0.0,
                    'prompt_tokens': int(encoded['attention_mask'][row].sum())}
    cfg = model.config
    result = {'run': name, 'role': role, 'condition': condition_id, 'config_sha256': CONFIG_SHA256,
              'model': {'linear_parameters': linear_parameters(model), 'hidden': cfg.hidden_size, 'vocabulary': cfg.vocab_size,
                        'layers': cfg.num_hidden_layers, 'same_chat_template_as_pinned': same_template},
              'records': [records[r['id']] for r in rows if r['id'] in records], 'timing_seconds': timing,
              'environment': {'torch': torch.__version__, 'threads': torch.get_num_threads(), 'batch': size,
                              'transformers': __import__('transformers').__version__, 'python': sys.version.split()[0],
                              'device': 'cpu'}}
    (OUT / 'raw').mkdir(parents=True, exist_ok=True)
    (OUT / 'raw' / ('%s.json' % name)).write_text(json.dumps(result, indent=1) + '\n')
    print('%s: %d requests, %s' % (name, len(result['records']), {k: round(v, 1) for k, v in timing.items()}))


def answer_key(request_id, tokens):
    return hashlib.sha256(json.dumps([request_id, list(tokens)]).encode()).hexdigest()


def saved_runs():
    return {p.stem: json.loads(p.read_text()) for p in sorted((OUT / 'raw').glob('*.json'))}


def score(directory):
    """Token-DiFR margins of the reference for every distinct (request, answer) pair in the saved runs."""
    import torch
    import long_answer_check as lac
    load_config()
    lock = json.loads(cs.LOCK.read_text())
    if not cs.verify_model(directory):
        raise SystemExit('Honest model files do not match every pinned hash; stopping')
    model, tokenizer = cs.load(directory, {'id': 'R'}, lock)
    rows = {r['id']: r for r in load_requests()}
    unique = {}
    for run_ in saved_runs().values():
        for record in run_['records']:
            unique.setdefault(answer_key(record['id'], record['answer_tokens']), (record['id'], record['answer_tokens']))
    path = OUT / 'difr.json'
    done = json.loads(path.read_text()) if path.exists() else {'answers': {}, 'seconds': 0.0}
    for key, (request_id, tokens) in sorted(unique.items()):
        if key in done['answers'] or not tokens:
            continue
        prompt = cs.prompt_text(tokenizer, {'id': 'R'}, lock['prompt'] + rows[request_id]['text'])
        prompt_ids = tokenizer(prompt, return_tensors='pt')['input_ids'][0].tolist()
        t = time.perf_counter()
        with torch.inference_mode():
            logits = model(input_ids=torch.tensor([prompt_ids + list(tokens)])).logits[0]
        done['seconds'] += time.perf_counter() - t
        done['answers'][key] = {'id': request_id, 'tokens': list(tokens),
                                'scores': lac.token_margins(logits, len(prompt_ids), list(tokens))}
        if len(done['answers']) % 50 == 0:
            path.write_text(json.dumps(done, indent=1) + '\n')
    path.write_text(json.dumps(done, indent=1) + '\n')
    print('scored %d distinct answers in %.0f s' % (len(done['answers']), done['seconds']))


# ---------- the analysis (pure functions over saved records) ----------

def log_comb(n, k):
    if k < 0 or k > n:
        return float('-inf')
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def p_none(n, flagged, k):
    """Probability that a uniform sample of k from n contains none of `flagged` items."""
    if k > n - flagged:
        return 0.0
    return math.exp(log_comb(n - flagged, k) - log_comb(n, k))


def p_at_most(n, marked, k, t, excluded=0):
    """P(sample of k from n holds none of `excluded` items and at most t of `marked` items)."""
    rest = n - marked - excluded
    total = 0.0
    for b in range(0, min(t, marked, k) + 1):
        if k - b <= rest:
            total += math.exp(log_comb(marked, b) + log_comb(rest, k - b) - log_comb(n, k))
    return total


def catch_probabilities(features, substituted, k, t):
    """Exact catch probability of each check when `substituted` requests were answered by the cheat.

    features: per request {'flip': label differs, 'p': logprob flag, 'p_mimic': mimicked logprob flag, 'd': DiFR flag}."""
    n = len(features)
    flips = sum(1 for i in substituted if features[i]['flip'])
    out = {'L-labels': 1 - p_at_most(n, flips, k, t)}
    for check, key in (('P-logprobs', 'p'), ('P-logprobs-mimic', 'p_mimic'), ('D-token-difr', 'd')):
        out[check] = 1 - p_none(n, sum(1 for i in substituted if features[i][key]), k)
    for check, key in (('S-steppe', 'p'), ('S-steppe-mimic', 'p_mimic')):
        flagged = sum(1 for i in substituted if features[i][key] or features[i]['d'])
        flip_only = sum(1 for i in substituted if features[i]['flip'] and not (features[i][key] or features[i]['d']))
        out[check] = 1 - p_at_most(n, flip_only, k, t, excluded=flagged)
    return out


def binomial_tail_above(k, p, t):
    return 1 - sum(math.comb(k, j) * p ** j * (1 - p) ** (k - j) for j in range(t + 1))


def estimated_catch(features, substituted, n, k, t):
    """The cheater's own estimate on its split: binomial rates, as if the job were large."""
    rate = lambda pred: sum(1 for i in substituted if pred(features[i])) / n
    flip = rate(lambda f: f['flip'])
    out = {'L-labels': binomial_tail_above(k, flip, t)}
    for check, key in (('P-logprobs', 'p'), ('P-logprobs-mimic', 'p_mimic'), ('D-token-difr', 'd')):
        out[check] = 1 - (1 - rate(lambda f, key=key: f[key])) ** k
    for check, key in (('S-steppe', 'p'), ('S-steppe-mimic', 'p_mimic')):
        q = rate(lambda f, key=key: f[key] or f['d'])
        b = rate(lambda f, key=key: f['flip'] and not (f[key] or f['d']))
        out[check] = 1.0 if q >= 1 else 1 - (1 - q) ** k * (1 - binomial_tail_above(k, b / (1 - q), t))
    return out


def fit_mimic(substitute, reference, ids):
    """Per option j, least squares lp_ref_j = a_j * lp_sub_j + b_j over the cheater split."""
    params = []
    for j in range(4):
        xs = [substitute[i]['option_logprobs'][j] for i in ids]
        ys = [reference[i]['option_logprobs'][j] for i in ids]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        var = sum((x - mx) ** 2 for x in xs)
        a = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / var if var else 0.0
        params.append((a, my - a * mx))
    return params


def mimic(record, params):
    return [a * x + b for (a, b), x in zip(params, record['option_logprobs'])]


def max_logprob_gap(a, b):
    return max(abs(x - y) for x, y in zip(a, b))


def option_gaps(record):
    top = max(range(4), key=lambda j: record['option_logits'][j])
    return top, [record['option_logits'][top] - record['option_logits'][j] for j in range(4)]


def thresholds(reference, variants, difr, ids):
    """tau_P and tau_D from the honest variants on the calibration split, by the registered rules."""
    worst_p, delta_h, worst_d = 0.0, 0.0, 0.0
    for run_ in variants:
        for i in ids:
            worst_p = max(worst_p, max_logprob_gap(run_[i]['option_logprobs'], reference[i]['option_logprobs']))
            top, ref_gaps = option_gaps(reference[i])
            gaps = [run_[i]['option_logits'][top] - run_[i]['option_logits'][j] for j in range(4)]
            delta_h = max(delta_h, max(abs(x - y) for x, y in zip(gaps, ref_gaps)))
            worst_d = max(worst_d, difr_score(difr, run_[i]))
    return {'tau_p': max(0.1, 2 * worst_p), 'tau_d': max(2 * delta_h, 2 * worst_d),
            'largest_honest_logprob_gap': worst_p, 'delta_h': delta_h, 'largest_honest_difr': worst_d}


def difr_score(difr, record):
    entry = difr.get(answer_key(record['id'], record['answer_tokens']))
    if entry is None:
        raise KeyError('no Token-DiFR score for %s' % record['id'])
    return max(entry['scores']) if entry['scores'] else float('inf')


def request_features(reference, cheat, difr, ids, tau, mimic_params=None):
    out = []
    for i in ids:
        ref, rec = reference[i], cheat[i]
        reported = mimic(rec, mimic_params) if mimic_params else rec['option_logprobs']
        out.append({'id': i, 'flip': rec['label'] != ref['label'],
                    'same_answer': rec['answer_tokens'] == ref['answer_tokens'],
                    'p': max_logprob_gap(rec['option_logprobs'], ref['option_logprobs']) > tau['tau_p'],
                    'p_mimic': max_logprob_gap(reported, ref['option_logprobs']) > tau['tau_p'],
                    'd': difr_score(difr, rec) > tau['tau_d'],
                    'confidence': rec['first_prob']})
    return out


def flops(record, model):
    return 2 * model['linear_parameters'] * (record['prompt_tokens'] + 1) + 2 * 2 * model['hidden'] * model['vocabulary']


def costs(reference_run, substitute_run, ids):
    ref = {r['id']: r for r in reference_run['records']}
    sub = {r['id']: r for r in substitute_run['records']}
    return {'honest': [flops(ref[i], reference_run['model']) for i in ids],
            'substitute': [flops(sub[i], substitute_run['model']) for i in ids]}


def saving(cost, substituted, gated):
    """1 - cheat cost / honest cost. A gated cheat pays the substitute on every request."""
    honest = sum(cost['honest'])
    paid = sum(cost['substitute']) if gated else sum(cost['substitute'][i] for i in substituted)
    paid += sum(cost['honest'][i] for i in range(len(cost['honest'])) if i not in substituted)
    return 1 - paid / honest


def gated_set(features, theta):
    return {i for i, f in enumerate(features) if f['confidence'] >= theta}


def random_set(n, rho, rng):
    return {i for i in range(n) if rng.random() < rho}


def report():
    raise SystemExit('The report step is added after registration, before any run is read')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    r = sub.add_parser('run')
    r.add_argument('--run', choices=sorted(RUNS), required=True)
    r.add_argument('--model-dir', required=True)
    s = sub.add_parser('score')
    s.add_argument('--model-dir', required=True)
    sub.add_parser('report')
    args = parser.parse_args(argv)
    if args.command == 'run':
        run(args.run, args.model_dir)
    elif args.command == 'score':
        score(args.model_dir)
    else:
        report()


if __name__ == '__main__':
    main()
