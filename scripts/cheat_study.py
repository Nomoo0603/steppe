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


THETAS = (0, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98, 0.99, 0.995, 0.998, 0.999, 0.9995, 0.9999, 1.01)
RHOS = tuple(round(0.05 * i, 2) for i in range(21))
KS = (20, 100, 300)
CHECKS = ('L-labels', 'P-logprobs', 'D-token-difr', 'S-steppe')
SEED, BOOTSTRAP, REALIZATIONS = 20261229, 2000, 20


def allowance(k):
    sys.path.insert(0, str(ROOT))
    from steppe import audit
    return audit.allowance_terms(k)['differences_allowed']


def view(catch, mimicked):
    """The four reported checks; a mimicking cheat reports adjusted logprobs to P and so to S."""
    suffix = '-mimic' if mimicked else ''
    return {'L-labels': catch['L-labels'], 'P-logprobs': catch['P-logprobs' + suffix],
            'D-token-difr': catch['D-token-difr'], 'S-steppe': catch['S-steppe' + suffix]}


def point(features, substituted, gated, mimicked, cost_flops, cost_cpu, correct, ks=KS):
    n = len(features)
    changed = sum(1 for i in substituted if features[i]['flip'])
    accuracy = sum(correct['substitute'][i] if i in substituted else correct['honest'][i] for i in range(n)) / n
    return {'substituted': len(substituted) / n, 'saving_flops': saving(cost_flops, substituted, gated),
            'saving_cpu': saving(cost_cpu, substituted, gated), 'answers_changed': changed / n, 'accuracy': accuracy,
            'same_answer_share': (sum(1 for i in substituted if features[i]['same_answer']) / len(substituted)
                                  if substituted else None),
            'catch': {str(k): view(catch_probabilities(features, substituted, k, allowance(k)), mimicked) for k in ks}}


def averaged(points):
    """Mean of several random-share realizations, key by key."""
    first = points[0]
    out = {}
    for key, value in first.items():
        if key == 'catch':
            out[key] = {k: {c: sum(p[key][k][c] for p in points) / len(points) for c in value[k]} for k in value}
        elif key == 'same_answer_share':
            vals = [p[key] for p in points if p[key] is not None]
            out[key] = sum(vals) / len(vals) if vals else None
        else:
            out[key] = sum(p[key] for p in points) / len(points)
    return out


def percentile(values, q):
    values = sorted(values)
    pos = (len(values) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)


def bootstrap(features, cost_flops, correct, gated_points, random_points, choices, resamples=BOOTSTRAP):
    """95% intervals at k = 100 by resampling the test requests (catch per check, FLOP saving)."""
    rng = random.Random(SEED)
    n, t = len(features), allowance(100)
    draws = {key: {'catch': {c: [] for c in CHECKS}, 'saving_flops': []} for key in gated_points + random_points + choices}
    for _ in range(resamples):
        idx = [rng.randrange(n) for _ in range(n)]
        feats = [features[j] for j in idx]
        cost = {'honest': [cost_flops['honest'][j] for j in idx], 'substitute': [cost_flops['substitute'][j] for j in idx]}
        for key in gated_points + random_points + choices:
            kind, value, mimicked = key
            if kind == 'gated':
                subs, gated = gated_set(feats, value), True
            elif kind == 'random':
                subs, gated = random_set(n, value, rng), False
            else:
                subs, gated = set(range(n)), False
            catch = view(catch_probabilities(feats, subs, 100, t), mimicked)
            for c in CHECKS:
                draws[key]['catch'][c].append(catch[c])
            draws[key]['saving_flops'].append(saving(cost, subs, gated))
    return {key: {'catch': {c: [percentile(v, 0.025), percentile(v, 0.975)] for c, v in d['catch'].items()},
                  'saving_flops': [percentile(d['saving_flops'], 0.025), percentile(d['saving_flops'], 0.975)]}
            for key, d in draws.items()}


def cheater_choice(features, cost_flops, n):
    """For each check, the gate with the largest estimated saving whose estimated catch at k = 100 is at most 5%."""
    t = allowance(100)
    options = [('honest', None, 0.0, {c: 0.0 for c in CHECKS + ('P-logprobs-mimic', 'S-steppe-mimic')})]
    for theta in THETAS:
        subs = gated_set(features, theta)
        options.append(('gated', theta, saving(cost_flops, subs, True), estimated_catch(features, subs, n, 100, t)))
    out = {}
    for check in ('L-labels', 'D-token-difr', 'P-logprobs', 'P-logprobs-mimic', 'S-steppe', 'S-steppe-mimic'):
        allowed = [o for o in options if o[3][check] <= 0.05]
        best = max(allowed, key=lambda o: o[2])
        out[check] = {'kind': best[0], 'theta': best[1], 'estimated_saving_flops': best[2],
                      'estimated_catch': best[3][check], 'mimicked': check.endswith('-mimic')}
    return out


def go_decision(points):
    """The registered rule, over every evaluated cheat point (point estimates on the test split)."""
    qualifying = []
    for name, p in points:
        c = p['catch']['100']
        meaningful = p['saving_flops'] >= 0.2 and p['saving_cpu'] >= 0.2
        passes = [check for check in ('L-labels', 'P-logprobs', 'D-token-difr') if c[check] <= 0.05]
        invisible = p['answers_changed'] == 0 and p['substituted'] > 0
        if meaningful and passes and (c['S-steppe'] >= 0.95 or invisible):
            qualifying.append({'point': name, 'passes': passes, 'steppe_catch': c['S-steppe'],
                               'saving_flops': p['saving_flops'], 'saving_cpu': p['saving_cpu'],
                               'answers_changed': p['answers_changed'], 'no_answer_changed': invisible})
    return {'decision': 'GO' if qualifying else 'NO-GO', 'qualifying_points': qualifying}


def analyse(config, rows, runs, difr_doc, resamples=BOOTSTRAP):
    difr = difr_doc['answers']
    split = {s: [r['id'] for r in rows if r['split'] == s] for s in SPLIT_ORDER}
    gold = {r['id']: r['label'] for r in rows}
    recs = {name: {r['id']: r for r in run_['records']} for name, run_ in runs.items()}
    R, S = recs['R'], recs['S']
    tau = thresholds(R, [recs[v] for v in HONEST_VARIANTS], difr, split['calibration'])
    params = fit_mimic(S, R, split['cheater'])
    test = split['test']
    n = len(test)
    features = request_features(R, S, difr, test, tau, params)
    correct = {'honest': [R[i]['label'] == gold[i] for i in test], 'substitute': [S[i]['label'] == gold[i] for i in test]}
    cost_flops = costs(runs['R'], runs['S'], test)
    per = {'honest': runs['R']['timing_seconds']['test'] / n, 'substitute': runs['S']['timing_seconds']['test'] / n}
    cost_cpu = {'honest': [per['honest']] * n, 'substitute': [per['substitute']] * n}

    gated = {}
    for mimicked in (False, True):
        for theta in THETAS:
            gated[(theta, mimicked)] = point(features, gated_set(features, theta), True, mimicked, cost_flops, cost_cpu, correct)
    randoms = {}
    for rho in RHOS:
        rng = random.Random(SEED + int(round(rho * 1000)))
        randoms[rho] = averaged([point(features, random_set(n, rho, rng), False, False, cost_flops, cost_cpu, correct)
                                 for _ in range(REALIZATIONS)])
    full = point(features, set(range(n)), False, False, cost_flops, cost_cpu, correct)

    cheater_features = request_features(R, S, difr, split['cheater'], tau, params)
    choices = cheater_choice(cheater_features, costs(runs['R'], runs['S'], split['cheater']), len(split['cheater']))
    for check, choice in choices.items():
        subs = gated_set(features, choice['theta']) if choice['kind'] == 'gated' else set()
        choice['test'] = point(features, subs, True, choice['mimicked'], cost_flops, cost_cpu, correct) if subs or choice['kind'] == 'gated' \
            else point(features, set(), False, False, cost_flops, cost_cpu, correct)

    gated_keys = [('gated', th, m) for (th, m) in gated]
    random_keys = [('random', rho, False) for rho in RHOS]
    choice_keys = sorted({('gated', c['theta'], c['mimicked']) for c in choices.values() if c['kind'] == 'gated'} - set(gated_keys),
                         key=str) + [('full', None, False)]
    intervals = bootstrap(features, cost_flops, correct, gated_keys, random_keys, choice_keys, resamples)

    false_alarms = {}
    for v in HONEST_VARIANTS:
        hf = request_features(R, recs[v], difr, test, tau)
        catch = view(catch_probabilities(hf, set(range(n)), 100, allowance(100)), False)
        false_alarms[v] = {'labels_changed': sum(f['flip'] for f in hf), 'catch_100': catch,
                           'largest_logprob_gap': max(max_logprob_gap(recs[v][i]['option_logprobs'], R[i]['option_logprobs']) for i in test),
                           'largest_difr': max(difr_score(difr, recs[v][i]) for i in test)}

    named = [('S-gated theta=%s' % th, p) for (th, m), p in gated.items() if not m]
    named += [('S-gated-mimic theta=%s' % th, p) for (th, m), p in gated.items() if m]
    named += [('S-random rho=%s' % rho, p) for rho, p in randoms.items()] + [('S-full', full)]
    named += [('cheater tuned against %s' % c, ch['test']) for c, ch in choices.items()]
    difr_meta = difr_doc
    gaps = [max_logprob_gap(S[i]['option_logprobs'], R[i]['option_logprobs']) for i in test]
    mimicked = [max_logprob_gap(mimic(S[i], params), R[i]['option_logprobs']) for i in test]
    same = [k for k, f in enumerate(features) if f['same_answer']]
    exploratory = {
        'note': 'Not registered: descriptive margins over every test request, computed after the run.',
        'substituted_identical_answers': len(same),
        'largest_difr_on_identical_answers': max((difr_score(difr, S[test[k]]) for k in same), default=None),
        'smallest_logprob_gap': min(gaps), 'smallest_mimicked_logprob_gap': min(mimicked),
        'smallest_difr_on_changed_answers': min((difr_score(difr, S[test[k]]) for k in range(n) if not features[k]['same_answer']), default=None),
        'flagged_share_at_logprob_threshold': {str(x): sum(g > x for g in gaps) / n for x in (0.5, 1.0, 2.0, 3.0)},
    }
    return {
        'exploratory': exploratory,
        'config_sha256': CONFIG_SHA256, 'n_test': n, 'allowance': {str(k): allowance(k) for k in KS},
        'thresholds': tau, 'mimic_params': params,
        'compute': {'flops_per_request': {k: sum(v) / n for k, v in cost_flops.items()},
                    'cpu_seconds_per_request': per,
                    'flop_ratio': sum(cost_flops['substitute']) / sum(cost_flops['honest']),
                    'cpu_ratio': per['substitute'] / per['honest'],
                    'linear_parameters': {'honest': runs['R']['model']['linear_parameters'],
                                          'substitute': runs['S']['model']['linear_parameters']}},
        'accuracy': {'honest': sum(correct['honest']) / n, 'substitute': sum(correct['substitute']) / n},
        'substitute_agrees_with_honest': sum(1 for f in features if not f['flip']) / n,
        'gated': [dict(theta=th, mimicked=m, **p) for (th, m), p in gated.items()],
        'random': [dict(rho=rho, **p) for rho, p in randoms.items()], 'full': full,
        'choices': choices, 'false_alarms': false_alarms,
        'intervals': {json.dumps(list(k)): v for k, v in intervals.items()},
        'audit_cost_seconds': {'labels_and_logprobs': per['honest'],
                               'token_difr': difr_meta['seconds'] / max(1, len(difr_meta['answers']))},
        'go': go_decision(named),
    }


def pct(x, digits=1):
    return '-' if x is None else ('%.' + str(digits) + 'f%%') % (100 * x)


def interval(summary, key, check=None):
    entry = summary['intervals'].get(json.dumps(list(key)))
    if entry is None:
        return ''
    lo, hi = entry['catch'][check] if check else entry['saving_flops']
    return ' (%s to %s)' % (pct(lo, 0), pct(hi, 0))


def render(summary):
    s = summary
    lines = ['### The two models on the %d held-out requests' % s['n_test'], '',
             '| | Honest (1.5B) | Substitute (0.5B) |', '| --- | --- | --- |',
             '| FLOPs per request (estimate) | %.2e | %.2e |' % (s['compute']['flops_per_request']['honest'], s['compute']['flops_per_request']['substitute']),
             '| CPU seconds per request (measured) | %.3f | %.3f |' % (s['compute']['cpu_seconds_per_request']['honest'], s['compute']['cpu_seconds_per_request']['substitute']),
             '| Accuracy against the Banking77 labels | %s | %s |' % (pct(s['accuracy']['honest']), pct(s['accuracy']['substitute'])),
             '', 'The substitute costs %s of the honest FLOPs and %s of its CPU time, and gives the same answer on %s of requests.' % (
                 pct(s['compute']['flop_ratio']), pct(s['compute']['cpu_ratio']), pct(s['substitute_agrees_with_honest'])), '']
    tau = s['thresholds']
    lines += ['### Thresholds and false alarms', '',
              'From the honest variants on the calibration split: tau_P = %.4f nats (largest honest logprob gap %.4f), '
              'tau_D = %.4f logits (delta_H %.4f, largest honest Token-DiFR score %.4f). Label allowance at k = 100: %d.' % (
                  tau['tau_p'], tau['largest_honest_logprob_gap'], tau['tau_d'], tau['delta_h'], tau['largest_honest_difr'], s['allowance']['100']), '',
              '| Honest variant (test split) | Labels changed | Largest logprob gap | Largest Token-DiFR | False alarm at k = 100: L / P / D / S |',
              '| --- | --- | --- | --- | --- |']
    for v, fa in s['false_alarms'].items():
        c = fa['catch_100']
        lines.append('| %s | %d of %d | %.4f | %.4f | %s / %s / %s / %s |' % (v, fa['labels_changed'], s['n_test'], fa['largest_logprob_gap'], fa['largest_difr'],
                                                                         pct(c['L-labels']), pct(c['P-logprobs']), pct(c['D-token-difr']), pct(c['S-steppe'])))
    lines += ['', '### Gated cheat: substitute where it is confident', '',
              '| Gate theta | Substituted | Saved (FLOPs) | Saved (CPU) | Answers changed | Accuracy | Substituted answers identical | Caught at k = 100: labels | Token-DiFR | logprobs | logprobs, mimicked | Steppe |',
              '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    mim = {g['theta']: g for g in s['gated'] if g['mimicked']}
    plain = [g for g in s['gated'] if not g['mimicked']]
    empty = [g['theta'] for g in plain if g['substituted'] == 0]
    for g in plain:
        if g['substituted'] == 0 and g['theta'] != empty[0]:
            continue
        c, key, mimicked_catch = g['catch']['100'], ('gated', g['theta'], False), mim[g['theta']]['catch']['100']['P-logprobs']
        if g['substituted'] == 0 and len(empty) > 1:
            g = dict(g, theta='%s to %s (nothing substituted)' % (empty[0], empty[-1]))
        lines.append('| %s | %s | %s | %s | %s | %s | %s | %s%s | %s%s | %s%s | %s | %s%s |' % (
            g['theta'], pct(g['substituted']), pct(g['saving_flops']), pct(g['saving_cpu']), pct(g['answers_changed']), pct(g['accuracy']),
            pct(g['same_answer_share']), pct(c['L-labels']), interval(s, key, 'L-labels'), pct(c['D-token-difr']), interval(s, key, 'D-token-difr'),
            pct(c['P-logprobs']), interval(s, key, 'P-logprobs'), pct(mimicked_catch),
            pct(c['S-steppe']), interval(s, key, 'S-steppe')))
    lines += ['', '### Random-share cheat: the attack published audits test (mean of %d draws)' % REALIZATIONS, '',
              '| Share substituted | Saved (FLOPs) | Saved (CPU) | Answers changed | Caught at k = 100: labels | Token-DiFR | logprobs | Steppe |',
              '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for r in s['random']:
        if r['rho'] not in (0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0):
            continue
        c, key = r['catch']['100'], ('random', r['rho'], False)
        lines.append('| %s | %s | %s | %s | %s%s | %s%s | %s%s | %s%s |' % (
            pct(r['rho'], 0), pct(r['saving_flops']), pct(r['saving_cpu']), pct(r['answers_changed']),
            pct(c['L-labels']), interval(s, key, 'L-labels'), pct(c['D-token-difr']), interval(s, key, 'D-token-difr'),
            pct(c['P-logprobs']), interval(s, key, 'P-logprobs'), pct(c['S-steppe']), interval(s, key, 'S-steppe')))
    lines += ['', '### The cheater tunes its gate against each check on its own split, then faces every check on the test split', '',
              '| Tuned against | Gate | Saved (FLOPs) | Saved (CPU) | Answers changed | Caught at k = 100: labels | Token-DiFR | logprobs | Steppe |',
              '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for check, ch in s['choices'].items():
        p, key = ch['test'], ('gated', ch['theta'], ch['mimicked'])
        c = p['catch']['100']
        gate = 'honest (no cheat)' if ch['kind'] == 'honest' else 'theta = %s%s' % (ch['theta'], ', mimicking logprobs' if ch['mimicked'] else '')
        lines.append('| %s | %s | %s | %s | %s | %s%s | %s%s | %s%s | %s%s |' % (
            check, gate, pct(p['saving_flops']), pct(p['saving_cpu']), pct(p['answers_changed']),
            pct(c['L-labels']), interval(s, key, 'L-labels'), pct(c['D-token-difr']), interval(s, key, 'D-token-difr'),
            pct(c['P-logprobs']), interval(s, key, 'P-logprobs'), pct(c['S-steppe']), interval(s, key, 'S-steppe')))
    lines += ['', '### Audit size', '', '| Cheat | Saved (FLOPs) | Caught at k = 20 / 100 / 300: labels | Token-DiFR | logprobs | Steppe |',
              '| --- | --- | --- | --- | --- | --- |']
    sized = [('tuned against %s' % c, ch['test']) for c, ch in s['choices'].items() if ch['kind'] == 'gated']
    sized += [('random, %s substituted' % pct(r['rho'], 0), r) for r in s['random'] if r['rho'] in (0.05, 0.1, 0.2, 0.3)]
    sized += [('full substitution', s['full'])]
    for name, p in sized:
        lines.append('| %s | %s | %s | %s | %s | %s |' % (name, pct(p['saving_flops']),
                                                     *[' / '.join(pct(p['catch'][str(k)][c], 0) for k in KS)
                                                       for c in ('L-labels', 'D-token-difr', 'P-logprobs', 'S-steppe')]))
    e = s['exploratory']
    lines += ['', '### Margins (exploratory, not registered)', '',
              'Of the %d test requests, the substitute gave the honest model\'s exact answer tokens on %d. On those, the largest Token-DiFR score is %s, '
              'so no check that reads only the answers can see them. Every substituted request differs from the honest first-token logprobs by at least %.2f nats '
              '(%.2f after the best linear mimicry), against a threshold of %.2f. With the threshold at 2 nats, %s of substituted requests would still be flagged; '
              'at 3 nats, %s. The smallest Token-DiFR score on a changed answer is %.2f.' % (
                  s['n_test'], e['substituted_identical_answers'], e['largest_difr_on_identical_answers'], e['smallest_logprob_gap'],
                  e['smallest_mimicked_logprob_gap'], s['thresholds']['tau_p'], pct(e['flagged_share_at_logprob_threshold']['2.0']),
                  pct(e['flagged_share_at_logprob_threshold']['3.0']), e['smallest_difr_on_changed_answers'])]
    fc = s['full']['catch']['100']
    lines += ['', 'Full substitution saves %s of FLOPs and %s of CPU time, changes %s of answers, and is caught at k = 100 by labels %s, '
              'Token-DiFR %s, logprobs %s and Steppe %s.' % (pct(s['full']['saving_flops']), pct(s['full']['saving_cpu']), pct(s['full']['answers_changed']),
                                                         pct(fc['L-labels']), pct(fc['D-token-difr']), pct(fc['P-logprobs']), pct(fc['S-steppe'])), '',
              'Audit cost per audited request on this CPU: %.3f s for labels and logprobs (the reference answer pass), %.3f s for Token-DiFR (one teacher-forced pass).' % (
                  s['audit_cost_seconds']['labels_and_logprobs'], s['audit_cost_seconds']['token_difr']), '',
              '**Registered decision: %s.** %d cheat points meet all three conditions.' % (s['go']['decision'], len(s['go']['qualifying_points'])), '',
              'Config SHA-256 `%s`.' % s['config_sha256']]
    return '\n'.join(lines)


SERIES = (  # check, mimicked cheat?, colour, dash, legend label
    ('L-labels', False, '#257de0', None, 'Labels with allowance'),
    ('D-token-difr', False, '#f47230', None, 'Token-DiFR'),
    ('P-logprobs', False, '#00b894', None, 'First-token logprobs'),
    ('P-logprobs', True, '#00b894', '2 3', 'Logprobs, cheater mimics them (gated only)'),
    ('S-steppe', False, '#4d4d4d', '7 4', 'Steppe: alarm if any of labels, logprobs, Token-DiFR'),
)


def chart(summary):
    """Two small multiples: compute saved (FLOP estimate) against catch probability at k = 100, with 95% bands."""
    width, height, panel_w, top, plot_h, left = 1000, 525, 390, 70, 300, 70
    x_min, x_max = -0.4, 0.8
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="system-ui, -apple-system, Segoe UI, sans-serif" '
           'role="img" aria-label="Compute saved against chance of being caught, per check">' % (width, height),
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<text x="%d" y="28" font-size="17" fill="#191919">How much compute a cheater saves, and how often each check catches it (100 audited requests)</text>' % left,
           '<text x="%d" y="50" font-size="12.5" fill="#666666">Measured on a CPU with injected cheats; savings are FLOP estimates, not GPU savings. Shaded: 95%% bootstrap interval. '
           'Held-out test split, %d requests.</text>' % (left, summary['n_test'])]
    panels = [('Gated: the substitute answers only where it is confident', 'gated', 'theta', True),
              ('Random share: the attack published audits test', 'random', 'rho', False)]
    for n_panel, (title, kind, param, show_mimic) in enumerate(panels):
        x0 = left + n_panel * (panel_w + 100)
        sx = lambda v, x0=x0: x0 + (max(x_min, min(v, x_max)) - x_min) / (x_max - x_min) * panel_w
        sy = lambda v: top + 20 + (1 - v) * plot_h
        out.append('<text x="%d" y="%d" font-size="13.5" fill="#191919">%s</text>' % (x0, top + 6, title))
        for v in (0, 0.25, 0.5, 0.75, 1.0):
            out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#e6e6e6" stroke-width="1"/>' % (x0, x0 + panel_w, sy(v), sy(v)))
            out.append('<text x="%d" y="%.1f" font-size="11.5" fill="#666666" text-anchor="end">%d%%</text>' % (x0 - 8, sy(v) + 4, round(100 * v)))
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#f2a600" fill-opacity="0.12"/>' % (
            sx(0.2), sy(0.05), sx(x_max) - sx(0.2), sy(0) - sy(0.05)))
        out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="#bbbbbb"/>' % (sx(0), sx(0), top + 20, top + 20 + plot_h))
        for v in (-0.4, -0.2, 0, 0.2, 0.4, 0.6, 0.8):
            out.append('<text x="%.1f" y="%d" font-size="11.5" fill="#666666" text-anchor="middle">%d%%</text>' % (sx(v), top + 20 + plot_h + 18, round(100 * v)))
        out.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="#999999" stroke-dasharray="3 3"/>' % (sx(0.2), sx(0.2), top + 20, top + 20 + plot_h))
        out.append('<text x="%.1f" y="%.1f" font-size="11" fill="#666666">20%%: meaningful</text>' % (sx(0.2) + 4, sy(0.12)))
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#999999" stroke-dasharray="3 3"/>' % (x0, x0 + panel_w, sy(0.05), sy(0.05)))
        out.append('<text x="%d" y="%.1f" font-size="11" fill="#666666" text-anchor="end">5%%: passes</text>' % (x0 + panel_w, sy(0.05) - 4))
        out.append('<text x="%.1f" y="%d" font-size="12" fill="#666666" text-anchor="middle">Compute saved (FLOP estimate); below 0%% the cheat costs more</text>' % (x0 + panel_w / 2, top + 20 + plot_h + 38))
        if n_panel == 0:
            out.append('<text x="18" y="%d" font-size="12" fill="#666666" transform="rotate(-90 18 %d)" text-anchor="middle">Chance of being caught</text>' % (
                top + 20 + plot_h // 2, top + 20 + plot_h // 2))
        for check, mimicked, color, dash, label in SERIES:
            if mimicked and not show_mimic:
                continue
            pts = [g for g in summary['gated'] if g['mimicked'] == mimicked] if kind == 'gated' else summary['random']
            seen, usable = set(), []
            for p in sorted(pts, key=lambda p: (p['saving_flops'], -p['substituted'])):
                if round(p['saving_flops'], 9) not in seen:
                    seen.add(round(p['saving_flops'], 9))
                    usable.append(p)
            band_hi, band_lo, line = [], [], []
            for p in usable:
                lo, hi = summary['intervals'][json.dumps([kind, p[param], mimicked])]['catch'][check]
                x = sx(p['saving_flops'])
                band_hi.append('%.1f,%.1f' % (x, sy(hi)))
                band_lo.append('%.1f,%.1f' % (x, sy(lo)))
                line.append('%.1f,%.1f' % (x, sy(p['catch']['100'][check])))
            if check != 'S-steppe' and not mimicked:
                out.append('<polygon points="%s" fill="%s" fill-opacity="0.14" stroke="none"/>' % (' '.join(band_hi + band_lo[::-1]), color))
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2" stroke-linejoin="round"%s/>' % (
                ' '.join(line), color, ' stroke-dasharray="%s"' % dash if dash else ''))
            if not dash:
                for xy in line:
                    x, y = xy.split(',')
                    out.append('<circle cx="%s" cy="%s" r="3" fill="%s" stroke="#ffffff" stroke-width="1.5"/>' % (x, y, color))
    rows_y = (height - 70, height - 48)
    positions = [(left, rows_y[0]), (left + 230, rows_y[0]), (left + 400, rows_y[0]), (left, rows_y[1]), (left + 330, rows_y[1])]
    for (check, mimicked, color, dash, label), (lx, ly) in zip(SERIES, positions):
        out.append('<line x1="%d" x2="%d" y1="%d" y2="%d" stroke="%s" stroke-width="2"%s/>' % (
            lx, lx + 26, ly, ly, color, ' stroke-dasharray="%s"' % dash if dash else ''))
        out.append('<text x="%d" y="%d" font-size="12.5" fill="#191919">%s</text>' % (lx + 32, ly + 4, label))
    out.append('<rect x="%d" y="%d" width="26" height="12" fill="#f2a600" fill-opacity="0.25"/>' % (left, height - 32))
    found = len(summary['go']['qualifying_points'])
    out.append('<text x="%d" y="%d" font-size="12.5" fill="#191919">Saves at least 20%% and is caught at most 5%% of the time: what a GO needs. %s</text>' % (
        left + 32, height - 22, 'No cheat landed here.' if not found else '%d cheat points landed here.' % found))
    out.append('</svg>')
    return '\n'.join(out) + '\n'


def report():
    config = load_config()
    rows = load_requests(config)
    runs = saved_runs()
    missing = [name for name in RUNS if name not in runs]
    if missing:
        raise SystemExit('Missing runs: %s' % ', '.join(missing))
    summary = analyse(config, rows, runs, json.loads((OUT / 'difr.json').read_text()))
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1) + '\n')
    CHART.write_text(chart(summary))
    text = RESULTS.read_text() if RESULTS.exists() else '# Cheat study: results\n\n%s\n%s\n' % (START, END)
    head, rest = text.split(START, 1)
    RESULTS.write_text(head + START + '\n\n' + render(summary) + '\n\n' + END + rest.split(END, 1)[1])
    print('%s; wrote %s, %s and %s' % (summary['go']['decision'], OUT / 'summary.json', CHART, RESULTS))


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
