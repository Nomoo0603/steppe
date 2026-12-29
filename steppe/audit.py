"""Commit-then-audit acceptance for batch outputs from an untrusted provider.

Output-level protocol, stdlib only:
1. The contract fixes the inputs, model/runtime hashes, sample size k and the
   mismatch allowance. It also stores the hash of a buyer nonce that the
   provider cannot see (commit).
2. The provider executes, then publishes a Merkle root over every
   (id, input hash, output) record before learning the nonce.
3. The buyer reveals the nonce. The audit sample is derived from
   SHA-256(contract hash, root, nonce), so the provider could not predict it
   and the buyer could not pick it after seeing outputs.
4. The provider opens the sampled leaves with Merkle proofs. A trusted
   reference re-executes those inputs and compares the outputs under the
   contract's allowance.

What this does and does not establish: it binds the provider to one answer
per item before sampling and bounds the fraction of wrong outputs with
explicit probabilities. It is not a cryptographic proof that a given model
ran, does not inspect activations (compare TOPLOC, arXiv:2501.16007) and is
not refereed delegation (compare Verde, arXiv:2502.19405). It assumes that the
reference is honest and that honest cross-hardware disagreement is measured,
not assumed.
"""
import hashlib
import math

from .engine import canonical, digest


def _h(prefix, data):
    return hashlib.sha256(prefix + data).digest()


def leaf(record):
    """RFC 6962-style domain-separated leaf hash of one canonical record."""
    if set(record) != {'id', 'input_sha256', 'output'}:
        raise ValueError('Leaf records need exactly id, input_sha256 and output')
    return _h(b'\x00', canonical(record).encode())


def _levels(leaves):
    if not leaves:
        raise ValueError('Cannot commit to an empty batch')
    levels = [list(leaves)]
    while len(levels[-1]) > 1:
        current, parent = levels[-1], []
        for i in range(0, len(current), 2):
            parent.append(_h(b'\x01', current[i] + current[i + 1]) if i + 1 < len(current) else current[i])
        levels.append(parent)
    return levels


def merkle_root(records):
    return _levels([leaf(r) for r in records])[-1][0].hex()


def proof(records, index):
    """Sibling path for records[index]. Odd nodes are carried up without a sibling."""
    levels = _levels([leaf(r) for r in records])
    path = []
    for level in levels[:-1]:
        sibling = index ^ 1
        if sibling < len(level):
            path.append({'side': 'left' if sibling < index else 'right', 'hash': level[sibling].hex()})
        else:
            path.append({'side': 'none', 'hash': None})
        index //= 2
    return path


def verify_proof(record, path, root):
    node = leaf(record)
    for step in path:
        if step['side'] == 'left':
            node = _h(b'\x01', bytes.fromhex(step['hash']) + node)
        elif step['side'] == 'right':
            node = _h(b'\x01', node + bytes.fromhex(step['hash']))
        elif step['side'] != 'none':
            raise ValueError('Invalid proof step')
    return node.hex() == root


def nonce_commitment(nonce):
    return hashlib.sha256(nonce.encode()).hexdigest()


def sample_indices(contract_hash, root, nonce, n, k):
    """Uniform sample of k distinct indices from range(n): partial Fisher-Yates
    driven by SHA-256 in counter mode, with rejection sampling so it is unbiased."""
    if not 1 <= k <= n:
        raise ValueError('Sample size must be between 1 and the batch size')
    seed = hashlib.sha256(canonical({'contract': contract_hash, 'root': root, 'nonce': nonce}).encode()).digest()
    counter = 0

    def below(bound):
        nonlocal counter
        limit = (1 << 256) - ((1 << 256) % bound)
        while True:
            value = int.from_bytes(hashlib.sha256(seed + counter.to_bytes(8, 'big')).digest(), 'big')
            counter += 1
            if value < limit:
                return value % bound

    pool = list(range(n))
    for i in range(k):
        j = i + below(n - i)
        pool[i], pool[j] = pool[j], pool[i]
    return sorted(pool[:k])


def detection_probability(n, bad, k):
    """P(at least one of `bad` wrong items lands in a uniform k-of-n sample), hypergeometric."""
    if not 0 <= bad <= n or not 0 <= k <= n:
        raise ValueError('Invalid batch, fault or sample size')
    if bad == 0:
        return 0.0
    miss = 1.0
    for i in range(k):
        if n - bad - i <= 0:
            return 1.0
        miss *= (n - bad - i) / (n - i)
    return 1 - miss


def required_sample(n, bad_fraction, target):
    """Smallest k that detects a fault rate `bad_fraction` with probability >= target."""
    bad = max(1, math.ceil(n * bad_fraction))
    lo, hi = 1, n
    while lo < hi:
        mid = (lo + hi) // 2
        if detection_probability(n, bad, mid) >= target:
            hi = mid
        else:
            lo = mid + 1
    return lo


def binomial_tail(k, q, t):
    """P(X > t) for X ~ Binomial(k, q): the false-rejection risk for an honest
    provider whose true cross-hardware disagreement rate is q, given allowance t."""
    if not 0 <= q <= 1:
        raise ValueError('Invalid rate')
    try:
        return math.fsum(math.comb(k, i) * q ** i * (1 - q) ** (k - i) for i in range(t + 1, k + 1))
    except OverflowError:  # past about 1,000 samples: the same sum in log space
        lq, lp = math.log(q), math.log1p(-q)
        log_c = lambda i: math.lgamma(k + 1) - math.lgamma(i + 1) - math.lgamma(k - i + 1)
        return min(1.0, math.fsum(math.exp(log_c(i) + i * lq + (k - i) * lp) for i in range(max(t + 1, 0), k + 1)))


def miss_probability(k, bad_rate, t):
    """P(X <= t) for X ~ Binomial(k, bad_rate): a supplier whose answers differ at `bad_rate` passes allowance t."""
    return max(0.0, 1 - binomial_tail(k, bad_rate, t))


def choose_allowance(k, honest_rate, target=0.01):
    """Smallest allowance t with P(an honest supplier at `honest_rate` shows more than t differences in k) <= target."""
    if not 0 < target < 1:
        raise ValueError('Invalid target')
    t = 0
    while t < k and binomial_tail(k, honest_rate, t) > target:
        t += 1
    return t


HONEST = None


def honest_differences():
    """The stated honest-difference rate and the bad rates it is compared with (data/honest-differences.json)."""
    global HONEST
    if HONEST is None:
        import json
        from pathlib import Path
        HONEST = json.loads((Path(__file__).resolve().parents[1] / 'data/honest-differences.json').read_text())
    return HONEST


def allowance_terms(k, honest_rate=None, target=None, allowed=None):
    """The allowance for k compared answers and both of its errors: honest suppliers rejected and bad ones missed.

    allowed: a fixed allowance to report on instead of choosing one."""
    stated = honest_differences()
    borrowed = honest_rate is None
    honest_rate = stated['honest_rate'] if borrowed else honest_rate
    target = stated['false_reject_target'] if target is None else target
    t = choose_allowance(k, honest_rate, target) if allowed is None else allowed
    rates = sorted({r for pair in stated['bad_rates'].values() for r in pair})
    return {'compared': k, 'differences_allowed': t, 'honest_rate': honest_rate,
            'honest_rate_source': ('borrowed from arXiv %s; not yet measured on Steppe GPUs' % stated['source']['arxiv']) if borrowed
            else 'given by whoever ran the check',
            'honest_rejected': binomial_tail(k, honest_rate, t),
            'bad_missed': {'%.2f%%' % (100 * r): miss_probability(k, r, t) for r in rates}}


def zero_failure_upper_bound(observations, confidence=0.95):
    """One-sided upper confidence bound on a rate after zero events in `observations` trials."""
    return 1 - (1 - confidence) ** (1 / observations)


def deterrence(n, k, unit_cost_saved, penalty):
    """Expected profit from silently skipping work when any audited mismatch forfeits `penalty`.

    Expected profit f(m) = m*unit_cost_saved - penalty*P(detect | m bad items).
    P is concave in m, so f is convex and its maximum lies at m=1 or m=n.
    Cheating is irrational for a risk-neutral provider when both endpoints are <= 0.
    """
    worst = max((m * unit_cost_saved - penalty * detection_probability(n, m, k), m) for m in (1, n))
    return {'deterred': worst[0] <= 0, 'worst_expected_profit': worst[0], 'worst_bad_items': worst[1]}


def commit(records):
    return {'n': len(records), 'root': merkle_root(records)}


def open_sample(records, indices):
    return [{'index': i, 'record': records[i], 'proof': proof(records, i)} for i in indices]


def audit(contract, commitment, nonce, openings, reference_outputs):
    """Buyer-side verification. reference_outputs maps id -> trusted output.

    Returns a decision with every reason; nothing is inferred for unopened items.
    """
    reasons = []
    contract_hash = digest(contract)
    if nonce_commitment(nonce) != contract['nonce_commitment']:
        reasons.append('nonce does not match the pre-execution commitment')
    if commitment['n'] != contract['items']:
        reasons.append('commitment covers a different number of items')
    expected = sample_indices(contract_hash, commitment['root'], nonce, contract['items'], contract['sample_size'])
    if [o['index'] for o in openings] != expected:
        reasons.append('opened indices differ from the derived sample')
    mismatches, invalid = [], []
    for opening in openings:
        record = opening['record']
        if not verify_proof(record, opening['proof'], commitment['root']):
            reasons.append('Merkle proof failed for index %d' % opening['index'])
            continue
        if record['input_sha256'] != contract['input_hashes'][opening['index']]:
            reasons.append('input hash differs for index %d' % opening['index'])
        if record['output'] not in contract['valid_outputs']:
            invalid.append(record['id'])
        if record['output'] != reference_outputs.get(record['id']):
            mismatches.append(record['id'])
    if len(mismatches) > contract['max_mismatches']:
        reasons.append('%d audited mismatches exceed allowance %d' % (len(mismatches), contract['max_mismatches']))
    return {'accepted': not reasons, 'reasons': reasons, 'sampled': len(expected), 'mismatches': mismatches,
            'invalid_outputs': invalid, 'contract_sha256': contract_hash, 'root': commitment['root']}
