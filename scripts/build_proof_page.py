"""Build the public website (site/index.html and site/audit.html) from templates and saved evidence.

Every number on the audit page is read from repository evidence or computed by the same
functions the tests cover; nothing is typed in by hand. Vercel serves site/ as static files.
"""
import argparse
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from steppe import audit  # noqa: E402

TEMPLATE = ROOT / 'scripts/templates/proof_of_delivery.html'
LANDING = ROOT / 'scripts/templates/landing.html'
SHARED = ROOT / 'scripts/templates/shared'
SITE = ROOT / 'site'
SITE_URL = 'https://www.steppe.works'
NV = ROOT / 'evidence/milestone3/nvidia-reference'


def shared(page, current=None):
    """Insert the pieces both pages share: fonts, brand styles, nav and footer."""
    nav = (SHARED / 'nav.html').read_text()
    if current:
        nav = nav.replace('href="%s">' % current, 'href="%s" aria-current="page">' % current, 1)
    for marker, value in (('<!--SHARED_HEAD-->', (SHARED / 'head.html').read_text().rstrip('\n')),
                          ('/*BRAND_CSS*/', (SHARED / 'brand.css').read_text().rstrip('\n')),
                          ('<!--NAV-->', nav.rstrip('\n')),
                          ('<!--FOOTER-->', (SHARED / 'footer.html').read_text().rstrip('\n'))):
        if page.count(marker) != 1:
            raise ValueError('template needs exactly one %s' % marker)
        page = page.replace(marker, value)
    return page


def render_landing():
    return shared(LANDING.read_text()).replace('{{SITE}}', SITE_URL)


def payload(path):
    data = json.loads(path.read_text())
    return data.get('payload', data)


def build_data():
    rows = json.loads((ROOT / 'data/banking77-evaluation.json').read_text())
    lock = json.loads((ROOT / 'data/shared-model-lock.json').read_text())
    mac = {r['id']: r['label'] for r in payload(ROOT / 'evidence/milestone3/local-fp16.json')['results']}
    nvidia = {r['id']: r['label'] for r in payload(NV / 'raw/reference-stable-eager/run-1.json')['output']['results']}
    fp16 = {r['id']: (r['label'], r['raw']) for r in payload(NV / 'raw/reference/run-0.json')['output']['results']}
    items = [{'id': r['id'], 'text': r['text'], 'truth': r['label'], 'mac': mac[r['id']], 'nvidia': nvidia[r['id']],
              'fp16': fp16[r['id']][0], 'fp16_raw': fp16[r['id']][1]} for r in rows]
    hashes = [hashlib.sha256(r['text'].encode()).hexdigest() for r in rows]

    def records(key):
        return [{'id': it['id'], 'input_sha256': h, 'output': it[key]} for it, h in zip(items, hashes)]

    root_nvidia, root_fp16 = audit.merkle_root(records('nvidia')), audit.merkle_root(records('fp16'))
    demo = json.loads((ROOT / 'evidence/milestone5/audit-demo.json').read_text())
    if demo['cases'][0]['root'] != root_nvidia or demo['cases'][1]['root'] != root_fp16:
        raise ValueError('Page roots do not match evidence/milestone5/audit-demo.json; regenerate the audit demo first')
    vector = {'contract_hash': 'steppe-page-sampler-vector', 'root': root_nvidia, 'nonce': 'steppe-page-vector-nonce', 'n': 100, 'k': 10}
    vector['indices'] = audit.sample_indices(vector['contract_hash'], vector['root'], vector['nonce'], 100, 10)

    receipt = payload(NV / 'compute-receipt.json')
    contract = json.loads((NV / 'contract.json').read_text())
    billing = payload(ROOT / 'evidence/closeout/billing-reconciliation.json')
    if not billing['itemized_usage_reconciled_with_balance']:
        raise ValueError('Billing is not reconciled; the page would overstate the evidence')
    warm = sorted(payload(NV / 'raw/durable-cli' / ('run-%d' % i) / 'receipt.json')['new_work_seconds'] for i in (1, 2, 3))
    tests = unittest.TestLoader().discover(str(ROOT / 'tests')).countTestCases()
    grid = json.loads((ROOT / 'evidence/milestone5/grid-flex.json').read_text())
    accuracy = sum(it['nvidia'] == it['truth'] for it in items) / len(items)
    agreement = sum(it['nvidia'] == it['mac'] for it in items)
    return {
        'items': items, 'labels': lock['labels'], 'roots': {'nvidia': root_nvidia, 'fp16': root_fp16}, 'vector': vector,
        'hashes': {'dataset': contract['payload']['dataset_hash'], 'artifact': contract['payload']['artifact_hash'],
                   'contract': contract['sha256'], 'receipt': json.loads((NV / 'compute-receipt.json').read_text())['sha256'],
                   'audit_evidence': demo['sha256']},
        'evidence': {'accuracy': accuracy, 'agreement': agreement, 'accepted_runs': len(demo['cross_hardware_agreement']['disagreements_per_run']) * 2,
                     'agreement_bound': demo['cross_hardware_agreement']['honest_disagreement_95pct_upper_bound'],
                     'tests': tests, 'spend_usd': float(billing['actual_reported_reference_usage_usd']),
                     'cap_usd': receipt['cost']['authorized_total'], 'warm_cli_new_work_seconds_median': warm[1]},
        'grid': {'rules': grid['rules'], 'fleet': grid['fleet'],
                 'winter_available_fraction_conservative': grid['winter_available_fraction_conservative'],
                 'job_vectors': [{k: v[k] for k in ('wall', 'submit', 'deadline', 'finish', 'pauses')} for v in grid['job_vectors']],
                 'evidence_sha256': grid['sha256']},
        'lazy': demo['lazy_provider_detection'], 'scale': demo['scaling_arithmetic'], 'tradeoff': demo['allowance_tradeoff'],
    }


DESCRIPTION = ("The saved answers from a rented NVIDIA GPU, including a run that silently failed, re-checked in your browser "
               "against a trusted reference. Part of Steppe, an open-source reproducibility test for AI inference.")


def social(site_url=SITE_URL, path='/audit', title='Steppe: replay the audit on real GPU outputs', description=DESCRIPTION):
    url = site_url.rstrip('/')
    return '\n'.join([
        '<meta name="description" content="%s">' % description,
        '<link rel="canonical" href="%s%s">' % (url, path),
        '<meta property="og:type" content="website">', '<meta property="og:site_name" content="Steppe">',
        '<meta property="og:title" content="%s">' % title, '<meta property="og:description" content="%s">' % description,
        '<meta property="og:url" content="%s%s">' % (url, path), '<meta property="og:image" content="%s/og.png">' % url,
        '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">', '<meta name="twitter:image" content="%s/og.png">' % url])


def render(data, site_url=SITE_URL):
    page = shared(TEMPLATE.read_text(), current='/audit')
    blob = json.dumps(data, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    page = page.replace('/*__STEPPE_DATA__*/null', blob)
    page = page.replace('<!--SOCIAL-->', social(site_url))
    head, body = page.split('<!--__BODY__-->', 1)
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + head + '</head>\n<body>\n' + body + '</body>\n</html>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-url', default=SITE_URL, help='canonical public URL used in link previews')
    args = parser.parse_args()
    data = build_data()
    SITE.mkdir(exist_ok=True)
    (SITE / 'audit.html').write_text(render(data, args.site_url))
    (SITE / 'index.html').write_text(render_landing())
    print('wrote site/index.html and site/audit.html (%d items, roots match audit evidence, %d tests)' % (len(data['items']), data['evidence']['tests']))


if __name__ == '__main__':
    main()
