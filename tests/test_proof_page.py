"""The shareable page is built from evidence and carries no account or infrastructure identifiers."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_proof_page as page  # noqa: E402


class ProofPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = page.build_data()
        cls.html = page.render(cls.data, True)
        cls.fragment = page.render(cls.data, False)

    def test_data_reconciles_with_evidence(self):
        self.assertEqual(len(self.data['items']), 100)
        self.assertEqual(self.data['evidence']['agreement'], 100)
        self.assertAlmostEqual(self.data['evidence']['accuracy'], 0.91)
        self.assertTrue(all(it['fp16'] is None for it in self.data['items']))
        self.assertEqual(len(self.data['vector']['indices']), 10)

    def test_no_account_or_infrastructure_identifiers(self):
        receipt = json.loads((page.NV / 'compute-receipt.json').read_text())['payload']
        for secret in (receipt['pod_id'], receipt.get('image'), 'ssh', 'api_key', 'Keychain'):
            if secret:
                self.assertNotIn(str(secret), self.html)

    def test_fragment_has_no_document_skeleton_and_standalone_does(self):
        self.assertTrue(self.html.startswith('<!doctype html>'))
        for tag in ('<!doctype', '<html', '<head>', '<body>'):
            self.assertNotIn(tag, self.fragment.lower())
        self.assertIn('<title>Steppe: live audit</title>', self.fragment[:8000])
        self.assertNotIn('/*__STEPPE_DATA__*/', self.html)

    def test_public_site_build(self):
        public = page.render(self.data, True, public=True, offers=False)
        self.assertNotIn('private', public.lower())
        self.assertNotIn('id="offer"', public)
        self.assertNotIn('<!--', public)
        self.assertIn('property="og:title"', public)
        self.assertNotIn('og:image', public)
        with_url = page.render(self.data, True, public=True, offers=False, site_url='https://example.vercel.app/')
        self.assertIn('content="https://example.vercel.app/og.png"', with_url)
        private = page.render(self.data, True)
        self.assertIn('id="offer"', private)
        self.assertNotIn('og:title', private)

    def test_committed_site_is_current(self):
        import re
        site = (ROOT / 'site/audit.html').read_text()
        url = re.search(r'property="og:url" content="([^"]+)/"', site)
        self.assertEqual(site, page.render(self.data, True, public=True, offers=False, site_url=url.group(1) if url else None))
        self.assertTrue((ROOT / 'site/og.png').exists())

    def test_landing_links_and_numbers(self):
        landing = (ROOT / 'site/index.html').read_text()
        self.assertEqual(landing, page.render_landing())
        self.assertIn('href="/audit"', landing)
        self.assertNotIn('private', landing.lower())
        facts = json.loads((ROOT / 'data/mongolia-grid-facts.json').read_text())['facts']
        self.assertIn('%d MW' % facts['announced_datacentre_mw']['value'], landing)
        self.assertIn('No Mongolian GPU has run Steppe yet', landing)
        self.assertEqual(self.data['evidence']['agreement'], 100)
        self.assertIn('100 of 100 match', landing)
        self.assertTrue(all(it['fp16'] is None for it in self.data['items']))
        self.assertIn('0 of 100 valid', landing)

    def test_both_pages_share_nav_footer_and_styles(self):
        import re
        landing = (ROOT / 'site/index.html').read_text()
        audit = (ROOT / 'site/audit.html').read_text()
        pick = lambda html, start, end: html[html.index(start):html.index(end, html.index(start)) + len(end)]
        for start, end in (('<header class="site-nav">', '</header>'), ('<footer class="site-footer">', '</footer>')):
            self.assertEqual(pick(landing, start, end).replace(' aria-current="page"', ''),
                             pick(audit, start, end).replace(' aria-current="page"', ''))
        brand = (ROOT / 'scripts/templates/shared/brand.css').read_text().rstrip('\n')
        self.assertIn(brand, landing)
        self.assertIn(brand, audit)
        self.assertNotIn('Unbounded', audit)
        self.assertIn('href="/audit" aria-current="page"', audit)

    def test_vercel_serves_only_the_site_folder(self):
        # Guards against publishing the private repository: a root deployment must serve site/ only.
        config = json.loads((ROOT / 'vercel.json').read_text())
        self.assertEqual(config['outputDirectory'], 'site')
        self.assertIsNone(config['framework'])

    def test_committed_page_is_current(self):
        self.assertEqual((ROOT / 'reports/STEPPE-Proof-of-Delivery.html').read_text(), self.html)


if __name__ == '__main__':
    unittest.main()
