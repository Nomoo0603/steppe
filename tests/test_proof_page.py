"""The public website is built from evidence, makes only supported claims and carries no account identifiers."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_proof_page as page  # noqa: E402

CANONICAL = 'https://www.steppe.works'


class WebsiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = page.build_data()
        cls.audit = page.render(cls.data)
        cls.landing = page.render_landing()

    def test_data_reconciles_with_evidence(self):
        self.assertEqual(len(self.data['items']), 100)
        self.assertEqual(self.data['evidence']['agreement'], 100)
        self.assertAlmostEqual(self.data['evidence']['accuracy'], 0.91)
        self.assertTrue(all(it['fp16'] is None for it in self.data['items']))
        self.assertEqual(len(self.data['vector']['indices']), 10)

    def test_committed_site_is_current(self):
        self.assertEqual((ROOT / 'site/audit.html').read_text(), self.audit)
        self.assertEqual((ROOT / 'site/index.html').read_text(), self.landing)
        self.assertTrue((ROOT / 'site/og.png').exists())

    def test_no_account_or_infrastructure_identifiers(self):
        receipt = json.loads((page.NV / 'compute-receipt.json').read_text())['payload']
        for html in (self.audit, self.landing):
            for secret in (receipt['pod_id'], receipt.get('image'), 'ssh ', 'api_key', 'Keychain', 'private preview'):
                if secret:
                    self.assertNotIn(str(secret), html)

    def test_canonical_domain_and_previews(self):
        for html, path in ((self.landing, '/'), (self.audit, '/audit')):
            self.assertIn('<link rel="canonical" href="%s%s">' % (CANONICAL, path), html)
            self.assertIn('property="og:image" content="%s/og.png"' % CANONICAL, html)
            self.assertIn('rel="icon"', html)
            self.assertNotIn('vercel.app', html)
            self.assertNotIn('{{SITE}}', html)
            self.assertTrue(html.startswith('<!doctype html>'))
        self.assertNotIn('/*__STEPPE_DATA__*/', self.audit)

    def test_landing_numbers_match_evidence(self):
        e = self.data['evidence']
        self.assertEqual((e['agreement'], round(e['accuracy'] * 100), e['accepted_runs']), (100, 91, 8))
        for text in ('0 of 100 answers valid', '100 of 100 matched the reference, in each of 8 runs', '262,995', '65,504',
                     '$0.15', '919 of them', 'transformers #33317', 'No live provider has been checked yet',
                     'No operator, provider or customer has taken part yet'):
            self.assertIn(text, self.landing)
        self.assertAlmostEqual(e['spend_usd'], 0.1516, places=4)
        scale = next(r for r in self.data['scale'] if r['items'] == 1_000_000 and r['fault_rate'] == 0.005 and r['target_detection'] == 0.99)
        self.assertEqual(scale['sample_size'], 919)
        diag = json.loads((page.NV / 'raw/attention-diagnostic.json').read_text())['first_attention_stats'][0]
        self.assertEqual(round(diag['fp32_unscaled_absmax']), 262995)

    def test_no_unsupported_claims(self):
        # Phrases an earlier draft used that the evidence does not support.
        for html in (self.landing, self.audit):
            low = html.lower()
            for phrase in ('certificate', 'every answer is correct', 'audit rejected the batch', 'non-binding',
                           '4 cents', '$2 billion', 'catch ai providers', 'openrouter --model &lt;model&gt; --yes'):
                self.assertNotIn(phrase, low)

    def test_mongolia_figures_match_sourced_facts(self):
        facts = json.loads((ROOT / 'data/mongolia-grid-facts.json').read_text())['facts']
        self.assertIn('roughly %d MW' % facts['announced_datacentre_mw']['value'], self.landing)
        self.assertIn('memoranda', self.landing)

    def test_both_pages_share_nav_footer_and_styles(self):
        pick = lambda html, start, end: html[html.index(start):html.index(end, html.index(start)) + len(end)]
        for start, end in (('<header class="site-nav">', '</header>'), ('<footer class="site-footer">', '</footer>')):
            self.assertEqual(pick(self.landing, start, end).replace(' aria-current="page"', ''),
                             pick(self.audit, start, end).replace(' aria-current="page"', ''))
        brand = (ROOT / 'scripts/templates/shared/brand.css').read_text().rstrip('\n')
        self.assertIn(brand, self.landing)
        self.assertIn(brand, self.audit)
        self.assertIn('href="/audit" aria-current="page"', self.audit)

    def test_internal_links_resolve(self):
        ids = set(re.findall(r'id="([^"]+)"', self.landing))
        for anchor in re.findall(r'href="/?#([^"]+)"', self.landing):
            self.assertIn(anchor, ids)
        for href in set(re.findall(r'href="https://github.com/Nomoo0603/steppe/(?:blob|tree)/main/([^"#]+)"', self.landing + self.audit)):
            self.assertTrue((ROOT / href).exists(), href)

    def test_vercel_serves_only_the_site_folder(self):
        # A root deployment must serve site/ only, never the rest of the repository.
        config = json.loads((ROOT / 'vercel.json').read_text())
        self.assertEqual(config['outputDirectory'], 'site')
        self.assertIsNone(config['framework'])


if __name__ == '__main__':
    unittest.main()
