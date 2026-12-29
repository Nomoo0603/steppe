"""Build the public website (site/index.html, grid.html, about.html and the evidence pages) from templates, docs and saved evidence.

The home page's audit figure, hashes and sampling table are read from repository evidence or
computed by the same functions the tests cover; nothing in them is typed in by hand. The grid
page is a labelled simulation built from evidence/milestone5/grid-flex.json; it is not linked from the home
page. The evidence pages (incident, evidence, pilot, sample-report) are rendered from docs/ by doc_pages.py.
CONTACT_EMAIL is the one place the public contact address is set. Vercel serves site/
as static files; /audit redirects to the home page (vercel.json).
"""
import argparse
import hashlib
import html
import json
import math
import sys
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
import doc_pages  # noqa: E402
from steppe import audit  # noqa: E402

LANDING = ROOT / 'scripts/templates/landing.html'
GRID = ROOT / 'scripts/templates/grid.html'
SHARED = ROOT / 'scripts/templates/shared'
SITE = ROOT / 'site'
SITE_URL = 'https://www.steppe.works'
ABOUT = ROOT / 'scripts/templates/about.html'
DOC = ROOT / 'scripts/templates/doc.html'
# Evidence pages: each is one doc from docs/, rendered by doc_pages.py. The title, description and lead
# are written here for a buyer; everything under the lead comes from the doc.
DOC_PAGES = {
    '/incident': {
        'doc': 'docs/fp16-attention-incident.md',
        'title': 'Steppe: a rented GPU returned 100 wrong answers and no error',
        'description': ('Incident report: a rented NVIDIA RTX 2000 Ada returned 100 invalid answers with no error, from FP16 '
                        'overflow in attention scores. How it was caught, diagnosed and fixed, with the evidence for each step.'),
        'lead': ('A rented NVIDIA GPU returned an invalid answer to all 100 requests and raised no error. The cause was a '
                 'common setting in the software that was run (FP16 attention in Transformers), not the hardware. Comparing '
                 'its answers with a reference run caught it, and the batch was rejected automatically. Below is the full record: what ran, '
                 'what failed and why, how it was fixed, and what this kind of check cannot see.'),
        'second': ('/pilot', 'Read the pilot guide'),
    },
    '/evidence': {
        'doc': 'docs/claims-and-evidence.md',
        'title': 'Steppe: claims and evidence',
        'description': ('Every claim Steppe makes, labelled measured, replayed, synthetic or arithmetic, with the files that '
                        'support it and what output agreement does not establish.'),
        'lead': ('Every claim on this site, with its status and the files that support it. The status says whether a number '
                 'was measured on real hardware, replayed from saved outputs, synthetic, arithmetic, or not done.'),
        'second': ('/pilot', 'Read the pilot guide'),
        'wide': True,
    },
    '/pilot': {
        'doc': 'docs/pilot/README.md',
        'title': 'Steppe: how a GPU test works',
        'description': ('A one-GPU reproducibility evaluation: a small public workload on your NVIDIA GPU, compared with a trusted '
                        'reference. What runs, what it needs, what is collected and what you get.'),
        'lead': ('How a GPU test works: what runs on your GPU, what your engineer does, what information leaves the machine '
                 'and what you get back. It is free and uses only public data.'),
        'second': ('/sample-report', 'See a sample report'),
    },
    '/sample-report': {
        'doc': 'docs/pilot/reference-report.md',
        'title': 'Steppe: sample reproducibility report',
        'description': ('A Workload Reproducibility Report built from the recorded rented-GPU runs: one rejected FP16 run and '
                        'eight accepted corrected runs, with the commands to re-check it.'),
        'lead': ('This is the report a GPU test produces, filled in with the recorded runs on one rented NVIDIA RTX 2000 Ada: '
                 'the first run rejected, eight corrected runs accepted.'),
        'second': ('/pilot', 'Read the pilot guide'),
        'wide': True,
    },
}
# Public routes, for the sitemap.
ROUTES = ['/', '/incident', '/evidence', '/pilot', '/sample-report', '/about', '/grid']
# The owner's public contact address, chosen by the owner for the website.
CONTACT_EMAIL = 'hello@steppe.works'
# A GPU test request starts with an email that already asks for what the pilot needs.
TEST_SUBJECT = 'GPU test with Steppe'
TEST_BODY = 'Provider:\nGPU type or endpoint:\nModel you plan to run:\nWhen you need to decide:\n'
NV = ROOT / 'evidence/milestone3/nvidia-reference'


def shared(page, current=None):
    """Insert the pieces both pages share: fonts, brand styles, nav and footer, marking the current page's links."""
    nav, footer = (SHARED / 'nav.html').read_text(), (SHARED / 'footer.html').read_text()
    if current:
        mark = lambda html: html.replace('href="%s">' % current, 'href="%s" aria-current="page">' % current)
        nav, footer = mark(nav), mark(footer)
    for marker, value in (('<!--SHARED_HEAD-->', (SHARED / 'head.html').read_text().rstrip('\n')),
                          ('/*BRAND_CSS*/', (SHARED / 'brand.css').read_text().rstrip('\n')),
                          ('<!--NAV-->', nav.rstrip('\n')),
                          ('<!--FOOTER-->', footer.rstrip('\n'))):
        if page.count(marker) != 1:
            raise ValueError('template needs exactly one %s' % marker)
        page = page.replace(marker, value)
    return page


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


ABOUT_TITLE = 'About Steppe'
ABOUT_DESCRIPTION = 'Steppe checks what rented GPUs and inference providers return, and rejects batches that differ from a reference you trust.'
GRID_TITLE = 'Steppe: scheduling batch AI work around grid peaks (simulation)'
GRID_DESCRIPTION = ("A simulation of batch AI work pausing at a checkpoint during winter evening grid peaks and still finishing "
                    "on time. Synthetic workload and rule-based peak windows, not real dispatch data.")


def social(site_url, path, title, description):
    url = site_url.rstrip('/')
    return '\n'.join([
        '<meta name="description" content="%s">' % description,
        '<link rel="canonical" href="%s%s">' % (url, path),
        '<meta property="og:type" content="website">', '<meta property="og:site_name" content="Steppe">',
        '<meta property="og:title" content="%s">' % title, '<meta property="og:description" content="%s">' % description,
        '<meta property="og:url" content="%s%s">' % (url, path), '<meta property="og:image" content="%s/og.png">' % url,
        '<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">', '<meta name="twitter:image" content="%s/og.png">' % url])


def blob(obj):
    """Inline JSON that cannot close the surrounding script element."""
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')


def short(digest):
    return digest[:16] + '\u2026'


def intent_order(items):
    """Intents in the order the dataset groups its requests, so the reference reads as a staircase."""
    return list(dict.fromkeys(it['truth'] for it in items))


def bars(outputs, order, reference=None):
    """One <i> per answer. Height class l1-l4 is the chosen intent; x is no valid answer; d differs from the reference."""
    out = []
    for i, value in enumerate(outputs):
        if value is None:
            out.append('<i class="x"></i>')
            continue
        cls = 'l%d' % (order.index(value) + 1)
        if reference is not None and value != reference[i]:
            cls += ' d'
        out.append('<i class="%s"></i>' % cls)
    return ''.join(out)


def scale_rows(scale):
    """Figure 3: sample sizes for a 99% chance of catching the fault, from evidence/milestone5/audit-demo.json."""
    rows = []
    for rate in (0.01, 0.005, 0.001):
        size = {r['items']: r['sample_size'] for r in scale if r['fault_rate'] == rate and r['target_detection'] == 0.99}
        rows.append('<tr%s><td>%s%%</td><td class="num">%s</td><td class="num">%s</td></tr>' % (
            ' class="hl"' if rate == 0.005 else '', '%g' % (rate * 100), format(size[10_000], ','), format(size[1_000_000], ',')))
    return ''.join(rows)


CALC_SIZES = (1_000, 10_000, 100_000, 1_000_000, 10_000_000, 100_000_000)
CALC_RATES = (0.0001, 0.0005, 0.001, 0.005, 0.01, 0.05)
CALC_DEFAULT = (1_000_000, 0.005)
CALC_TARGET = 0.99


def sample_needed(n, bad_fraction, target=CALC_TARGET):
    """The quantity steppe.audit.required_sample computes, with the same hypergeometric product and the same
    rounding of the wrong count, found by one linear pass instead of a binary search so 100 million stays fast."""
    bad = max(1, math.ceil(n * bad_fraction))
    miss = 1.0
    for i in range(n):
        if n - bad - i <= 0:
            return i + 1
        miss *= (n - bad - i) / (n - i)
        if 1 - miss >= target:
            return i + 1
    return n


def calculator():
    """Figure 3's calculator: answers to re-run for every batch size and wrong share it offers."""
    return {'sizes': list(CALC_SIZES), 'rates': list(CALC_RATES), 'target': CALC_TARGET,
            'k': [[sample_needed(n, r) for r in CALC_RATES] for n in CALC_SIZES],
            'bad': [[max(1, math.ceil(n * r)) for r in CALC_RATES] for n in CALC_SIZES]}


def share_text(x):
    """Percentages as the page's script prints them: one decimal from 1% up, two significant digits below."""
    p = 100 * x
    text = ('%.1f' % p) if p >= 1 else ('%.2g' % p)
    if 'e' in text:
        text = format(float(text), 'f')
    return (text.rstrip('0').rstrip('.') if '.' in text else text) + '%'


def calc_values(calc):
    si, ri = calc['sizes'].index(CALC_DEFAULT[0]), calc['rates'].index(CALC_DEFAULT[1])
    n, k, bad = calc['sizes'][si], calc['k'][si][ri], calc['bad'][si][ri]
    short_size = lambda v: '%gK' % (v / 1e3) if v < 1e6 else '%gM' % (v / 1e6)
    return {
        '{{CALC_SIZE}}': format(n, ','), '{{CALC_SIZE_I}}': str(si), '{{CALC_SIZE_MAX}}': str(len(calc['sizes']) - 1),
        '{{CALC_RATE}}': share_text(calc['rates'][ri]), '{{CALC_RATE_I}}': str(ri), '{{CALC_RATE_MAX}}': str(len(calc['rates']) - 1),
        '{{CALC_SIZE_TICKS}}': ''.join('<span>%s</span>' % short_size(v) for v in calc['sizes']),
        '{{CALC_RATE_TICKS}}': ''.join('<span>%s</span>' % share_text(v) for v in calc['rates']),
        '{{CALC_OUT}}': 'Re-run <b>%s</b><span>of %s answers (%s) for a 99%% chance of catching %s wrong %s.</span>' % (
            format(k, ','), format(n, ','), share_text(k / n), format(bad, ','), 'answer' if bad == 1 else 'answers'),
    }


# The commands each "Run it yourself" tab copies: the same replay commands as the README's quick start.
COPY_COMMANDS = {
    'fail': 'git clone https://github.com/Nomoo0603/steppe && cd steppe\n'
            'python3 -m steppe check --provider replay --label nvidia-fp16-eager --model Qwen2.5-1.5B \\\n'
            '  --replay evidence/milestone3/nvidia-reference/raw/reference/run-0.json',
    'fixed': 'git clone https://github.com/Nomoo0603/steppe && cd steppe\n'
             'python3 -m steppe check --provider replay --label nvidia-fixed --model Qwen2.5-1.5B \\\n'
             '  --replay evidence/milestone3/nvidia-reference/raw/reference-stable-eager/run-1.json',
}


def fill(page, values):
    for key, value in values.items():
        if key not in page:
            raise ValueError('template is missing %s' % key)
        page = page.replace(key, value)
    return page


def code(digest):
    return '<span title="%s">%s</span>' % (digest, short(digest))


RESERVED_DOMAINS = ('example.com', 'example.org', 'example.net')
RESERVED_SUFFIXES = ('.example', '.invalid', '.test', '.localhost')


def public_address(address):
    """The contact address, refused if it is a reserved placeholder domain that never delivers mail."""
    domain = address.rsplit('@', 1)[-1].lower()
    if '@' not in address or domain in RESERVED_DOMAINS or domain.endswith(RESERVED_SUFFIXES):
        raise ValueError('CONTACT_EMAIL %r is a placeholder; set the real public address before building the site' % address)
    return address


def contact(subject=None, body=None):
    query = [k + '=' + urllib.parse.quote(v) for k, v in (('subject', subject), ('body', body)) if v]
    mailto = 'mailto:' + public_address(CONTACT_EMAIL) + ('?' + '&amp;'.join(query) if query else '')
    return {'{{CONTACT_EMAIL}}': CONTACT_EMAIL, '{{CONTACT_MAILTO}}': mailto}


def render_landing(data, site_url=SITE_URL):
    items, order = data['items'], intent_order(data['items'])
    reference = [it['mac'] for it in items]
    calc = calculator()
    hero = {'order': order, 'labels': data['labels'], 'roots': data['roots'], 'vector': data['vector'], 'calc': calc,
            'hashes': {'artifact': data['hashes']['artifact']},
            'items': [{k: it[k] for k in ('id', 'text', 'mac', 'nvidia', 'fp16', 'fp16_raw')} for it in items]}
    page = fill(shared(LANDING.read_text()), {
        '{{SITE}}': site_url.rstrip('/'),
        '{{REF_BARS}}': bars(reference, order),
        '{{PROV_BARS}}': bars([it['fp16'] for it in items], order, reference),
        '{{ROOT_FP16}}': short(data['roots']['fp16']),
        '{{ROOT_NVIDIA}}': code(data['roots']['nvidia']),
        '{{HASH_DATASET}}': code(data['hashes']['dataset']),
        '{{HASH_ARTIFACT}}': code(data['hashes']['artifact']),
        '{{HASH_CONTRACT}}': code(data['hashes']['contract']),
        '{{SCALE_ROWS}}': scale_rows(data['scale']),
        '/*__STEPPE_DATA__*/null': blob(hero),
        **contact(TEST_SUBJECT, TEST_BODY),
        '{{COPY_FAIL}}': html.escape(COPY_COMMANDS['fail'], quote=True).replace('\n', '&#10;'),
        '{{COPY_FIXED}}': html.escape(COPY_COMMANDS['fixed'], quote=True).replace('\n', '&#10;'),
        **calc_values(calc),
    })
    return page


def render_about(site_url=SITE_URL):
    return fill(shared(ABOUT.read_text(), current='/about'), {
        '<!--SOCIAL-->': social(site_url, '/about', ABOUT_TITLE, ABOUT_DESCRIPTION), **contact()})


def render_doc(route, site_url=SITE_URL):
    meta = DOC_PAGES[route]
    h1, body, toc = doc_pages.render(meta['doc'])
    return fill(shared(DOC.read_text(), current=route), {
        '{{TITLE}}': html.escape(meta['title']),
        '<!--SOCIAL-->': social(site_url, route, html.escape(meta['title']), html.escape(meta['description'])),
        '{{H1}}': html.escape(h1),
        '{{LEAD}}': html.escape(meta['lead']),
        '{{TOC}}': '\n'.join('        <li><a href="#%s">%s</a></li>' % (anchor, html.escape(text)) for anchor, text in toc),
        '{{DOC_CLASS}}': 'doc wide' if meta.get('wide') else 'doc',
        '{{BODY}}': body,
        '{{CTA_SECOND}}': '<a class="button line" href="%s">%s</a>' % meta['second'],
    })


def sitemap(site_url=SITE_URL):
    url = site_url.rstrip('/')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + ''.join('  <url><loc>%s%s</loc></url>\n' % (url, route) for route in ROUTES) + '</urlset>\n')


def robots(site_url=SITE_URL):
    return 'User-agent: *\nAllow: /\nSitemap: %s/sitemap.xml\n' % site_url.rstrip('/')


def render_grid(data, site_url=SITE_URL):
    return fill(shared(GRID.read_text(), current='/grid'), {
        '<!--SOCIAL-->': social(site_url, '/grid', GRID_TITLE, GRID_DESCRIPTION),
        '/*__STEPPE_DATA__*/null': blob({'grid': data['grid']}),
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-url', default=SITE_URL, help='canonical public URL used in link previews')
    args = parser.parse_args()
    data = build_data()
    SITE.mkdir(exist_ok=True)
    (SITE / 'index.html').write_text(render_landing(data, args.site_url))
    (SITE / 'grid.html').write_text(render_grid(data, args.site_url))
    (SITE / 'about.html').write_text(render_about(args.site_url))
    for route in DOC_PAGES:
        (SITE / (route.strip('/') + '.html')).write_text(render_doc(route, args.site_url))
    (SITE / 'sitemap.xml').write_text(sitemap(args.site_url))
    (SITE / 'robots.txt').write_text(robots(args.site_url))
    stale = SITE / 'audit.html'
    if stale.exists():
        stale.unlink()
    print('wrote site/index.html, grid.html, about.html, %s, sitemap.xml and robots.txt (%d items, roots match audit evidence, %d tests)' % (', '.join(r.strip('/') + '.html' for r in DOC_PAGES), len(data['items']), data['evidence']['tests']))


if __name__ == '__main__':
    main()
