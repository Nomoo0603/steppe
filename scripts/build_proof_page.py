"""Build the shareable STEPPE proof-of-delivery page from saved evidence.

Every number on the page is read from repository evidence or computed by the
same functions the tests cover; nothing is typed in by hand. Writes a
standalone HTML file (opens offline in a browser) and, optionally, a fragment
for hosting where the document skeleton is added by the host.
"""
import argparse
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
from steppe import audit  # noqa: E402
import site_economics as econ  # noqa: E402

TEMPLATE = ROOT / 'scripts/templates/proof_of_delivery.html'
LANDING = ROOT / 'scripts/templates/landing.html'
SHARED = ROOT / 'scripts/templates/shared'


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
    return shared(LANDING.read_text())
OUT = ROOT / 'reports/STEPPE-Proof-of-Delivery.html'
NV = ROOT / 'evidence/milestone3/nvidia-reference'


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
    site = json.loads((ROOT / 'evidence/milestone5/site-economics.json').read_text())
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
                   'audit_evidence': demo['sha256'], 'economics_evidence': site['sha256']},
        'evidence': {'accuracy': accuracy, 'agreement': agreement, 'accepted_runs': len(demo['cross_hardware_agreement']['disagreements_per_run']) * 2,
                     'agreement_bound': demo['cross_hardware_agreement']['honest_disagreement_95pct_upper_bound'],
                     'tests': tests, 'spend_usd': float(billing['actual_reported_reference_usage_usd']),
                     'cap_usd': receipt['cost']['authorized_total'], 'warm_cli_new_work_seconds_median': warm[1]},
        'grid': {'facts': grid['facts']['facts'], 'derived': grid['derived'], 'rules': grid['rules'], 'fleet': grid['fleet'],
                 'winter_available_fraction_conservative': grid['winter_available_fraction_conservative'],
                 'job_vectors': [{k: v[k] for k in ('wall', 'submit', 'deadline', 'finish', 'pauses')} for v in grid['job_vectors']],
                 'evidence_sha256': grid['sha256']},
        'lazy': demo['lazy_provider_detection'], 'scale': demo['scaling_arithmetic'], 'tradeoff': demo['allowance_tradeoff'],
        'economics': {'assumptions': {k: v['value'] for k, v in econ.ASSUMPTIONS.items()},
                      'base': [{'ref_power': r['reference_power_usd_kwh'], 'ref_total': r['reference']['total'],
                                'mn_total': r['mongolia_equal_finance_and_use']['total'],
                                'points': r['utilization_points_that_erase_advantage'], 'wacc': r['wacc_that_erases_advantage']}
                               for r in site['base_case']],
                      'robustness': site['robustness'], 'scale': site['scale_check'], 'transfer': site['transfer_check']},
    }


DESCRIPTION = ("Mongolia can't power 863 MW of ordinary datacenters. It can power compute that steps aside for the winter peak, "
               "with delivery buyers abroad can verify. Live audit of real NVIDIA outputs in your browser.")


def strip(page, tag, keep):
    """Keep or drop <!--TAG-->...<!--/TAG--> blocks, always removing the markers."""
    start, end = '<!--%s-->' % tag, '<!--/%s-->' % tag
    while start in page:
        a = page.index(start)
        b = page.index(end, a)
        page = page[:a] + (page[a + len(start):b] if keep else '') + page[b + len(end):]
    return page


def social(site_url):
    tags = ['<meta name="description" content="%s">' % DESCRIPTION,
            '<meta property="og:type" content="website">', '<meta property="og:title" content="STEPPE: compute that steps aside">',
            '<meta property="og:description" content="%s">' % DESCRIPTION, '<meta name="twitter:card" content="summary_large_image">']
    if site_url:
        url = site_url.rstrip('/')
        tags += ['<meta property="og:url" content="%s/">' % url, '<meta property="og:image" content="%s/og.png">' % url,
                 '<meta name="twitter:image" content="%s/og.png">' % url]
    return '\n'.join(tags)


def render(data, standalone, public=False, offers=True, site_url=None):
    page = shared(TEMPLATE.read_text(), current='/audit')
    blob = json.dumps(data, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    page = page.replace('/*__STEPPE_DATA__*/null', blob)
    page = strip(page, 'PRIVATE', not public)
    page = strip(page, 'PUBLIC', public)
    page = strip(page, 'OFFERS', offers)
    page = page.replace('<!--SOCIAL-->', social(site_url) if public else '')
    if standalone:
        head, body = page.split('<!--__BODY__-->', 1)
        page = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                + head + '</head>\n<body>\n' + body + '</body>\n</html>\n')
    else:
        page = page.replace('<!--__BODY__-->', '')
    return page


SITE = ROOT / 'site'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default=str(OUT))
    parser.add_argument('--fragment', help='also write a host-wrapped fragment here')
    parser.add_argument('--site-url', help='public URL once deployed, for link-preview images (for example https://steppe.vercel.app)')
    args = parser.parse_args()
    data = build_data()
    Path(args.out).write_text(render(data, True))
    if args.fragment:
        Path(args.fragment).write_text(render(data, False))
    SITE.mkdir(exist_ok=True)
    (SITE / 'audit.html').write_text(render(data, True, public=True, offers=False, site_url=args.site_url))
    (SITE / 'index.html').write_text(render_landing())
    print('wrote', args.out, 'site/index.html and site/audit.html (public, no offers) (%d items, roots match audit evidence, %d tests)' % (len(data['items']), data['evidence']['tests']))


if __name__ == '__main__':
    main()
