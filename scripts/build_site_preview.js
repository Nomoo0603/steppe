// Render site/og.png (the 1200x630 link-preview card) and check both pages in Chromium.
// Usage: node scripts/build_site_preview.js   (needs Playwright with Chromium; no network)
// Run after scripts/build_proof_page.py. The card reuses the recorded answer bars from site/index.html:
// the reference run as a staircase above the line, the first GPU run's 100 invalid answers below it.
const { chromium } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');

const SITE = path.resolve(__dirname, '..', 'site');
const TYPES = { '.html': 'text/html; charset=utf-8', '.png': 'image/png', '.woff2': 'font/woff2', '.txt': 'text/plain; charset=utf-8' };

function band(html, id) {
  const m = html.match(new RegExp('<div class="band \\w+" id="' + id + '">(.*?)</div>'));
  if (!m) throw new Error('site/index.html has no #' + id + ' bars; run scripts/build_proof_page.py first');
  return m[1];
}

function card() {
  const html = fs.readFileSync(path.join(SITE, 'index.html'), 'utf8');
  return `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face { font-family: "Archivo"; src: url("/fonts/archivo.woff2") format("woff2"); font-weight: 100 900; font-stretch: 62% 125%; }
body { margin: 0; width: 1200px; height: 630px; box-sizing: border-box; padding: 56px 72px 52px; background: #F2F3EE; color: #111A24; font-family: "Archivo", sans-serif; display: flex; flex-direction: column; }
.brand { display: flex; align-items: center; gap: 14px; font-weight: 700; font-stretch: 112%; font-size: 34px; letter-spacing: -0.02em; }
.brand svg { width: 34px; height: 34px; fill: #111A24; } .brand .root { fill: #1F4FD6; }
h1 { margin: 34px 0 0; font-stretch: 118%; font-weight: 700; font-size: 70px; line-height: 0.98; letter-spacing: -0.035em; max-width: 900px; }
.fig { margin-top: auto; position: relative; }
.band { display: grid; grid-template-columns: repeat(100, 1fr); column-gap: 3px; height: 92px; }
.band.ref { align-items: end; } .band.prov { align-items: start; height: 30px; }
.band i { display: block; background: #111A24; }
.l1 { height: 25%; } .l2 { height: 50%; } .l3 { height: 75%; } .l4 { height: 100%; }
.band.prov i { background: #C1351F; height: 6px; }
.axis { height: 3px; background: #111A24; margin: 3px 0; }
.foot { display: flex; justify-content: space-between; align-items: flex-end; margin-top: 14px; font-size: 22px; color: #4F5964; }
.foot b { color: #111A24; font-weight: 600; }
.verdict { position: absolute; right: 0; top: -66px; font-stretch: 118%; font-weight: 700; font-size: 56px; letter-spacing: -0.03em; color: #C1351F; background: #F2F3EE; padding-left: 18px; }
</style></head><body>
<div class="brand"><svg viewBox="0 0 24 24"><rect class="root" x="10" y="4" width="4" height="4"/><rect x="4" y="10" width="4" height="4"/><rect x="16" y="10" width="4" height="4"/><rect x="1" y="16" width="4" height="4"/><rect x="7" y="16" width="4" height="4"/><rect x="13" y="16" width="4" height="4"/><rect x="19" y="16" width="4" height="4"/></svg>steppe</div>
<h1>Test the GPUs you&rsquo;re about to pay for.</h1>
<div class="fig"><div class="verdict">Rejected</div>
<div class="band ref">${band(html, 'ref')}</div><div class="axis"></div><div class="band prov">${band(html, 'prov')}</div>
<div class="foot"><span><b>Recorded:</b> a rented NVIDIA GPU. 0 of 100 answers valid, no error raised.</span><span>steppe.works</span></div></div>
</body></html>`;
}

// Use each interaction on the home page the way a visitor would, and report anything that does not behave.
async function interactions(page) {
  const issues = [];
  const shift = await page.evaluate(() => window.__shift);
  if (shift > 0.001) issues.push(`layout shift on load ${shift.toFixed(4)}`);
  // Figure 1: the 100 columns are one tab stop; arrow keys and End move the inspected request.
  const stops = await page.evaluate(() => [...document.querySelectorAll('#audit [tabindex], #audit button, #audit a, #audit summary')].filter(e => e.tabIndex >= 0).length);
  if (stops > 8) issues.push(`${stops} tab stops in Figure 1`);
  await page.focus('.hit'); await page.keyboard.press('End'); await page.keyboard.press('ArrowLeft');
  const now = await page.getAttribute('.hit', 'aria-valuenow'), text = await page.textContent('#readout');
  if (now !== '99' || !text.includes('Reference')) issues.push(`inspect by keyboard gave ${now}: ${text}`);
  const before = await page.evaluate(() => document.getElementById('readout').getBoundingClientRect().height);
  await page.keyboard.press('Home');
  const after = await page.evaluate(() => document.getElementById('readout').getBoundingClientRect().height);
  if (before !== after) issues.push('the inspect readout changes height');
  // Figure 3: the calculator gives the table's numbers.
  const rows = await page.evaluate(() => {
    const C = JSON.parse(JSON.stringify(D.calc)), out = [];
    for (const tr of document.querySelectorAll('.scale tbody tr')) {
      const cells = [...tr.children].map(td => td.textContent), rate = parseFloat(cells[0]) / 100;
      for (const [col, n] of [[1, 10000], [2, 1000000]]) {
        for (const [id, v] of [['c-size', C.sizes.indexOf(n)], ['c-rate', C.rates.findIndex(r => Math.abs(r - rate) < 1e-12)]]) {
          const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event('input'));
        }
        out.push([cells[col], document.querySelector('#c-out b').textContent]);
      }
    }
    return out;
  });
  if (rows.length !== 6 || rows.some(([want, got]) => want !== got)) issues.push(`calculator differs from the table: ${JSON.stringify(rows)}`);
  // Run it yourself: tabs switch panels, and the copy button confirms.
  await page.click('#tab-fixed');
  const shown = await page.evaluate(() => [getComputedStyle(document.getElementById('panel-fail')).display, getComputedStyle(document.getElementById('panel-fixed')).display]);
  if (shown[0] !== 'none' || shown[1] === 'none') issues.push(`tabs show ${shown}`);
  await page.click('#copy');
  await page.waitForFunction(() => document.getElementById('copy').textContent === 'Copied', null, { timeout: 3000 }).catch(() => issues.push('copy did not confirm'));
  return issues;
}

function serve() {
  return new Promise(resolve => {
    const server = http.createServer((req, res) => {
      let p = decodeURIComponent(req.url.split('?')[0].split('#')[0]);
      if (p === '/__card') { res.writeHead(200, { 'Content-Type': TYPES['.html'] }); return res.end(card()); }
      if (p === '/') p = '/index.html'; else if (!path.extname(p)) p += '.html';
      const file = path.resolve(SITE, '.' + path.posix.normalize(p));
      if (!file.startsWith(SITE + path.sep) || !fs.existsSync(file)) { res.writeHead(404); return res.end('not found'); }
      res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream' });
      fs.createReadStream(file).pipe(res);
    }).listen(0, '127.0.0.1', () => resolve(server));
  });
}

(async () => {
  const server = await serve();
  const base = `http://127.0.0.1:${server.address().port}`;
  const browser = await chromium.launch();
  const cardPage = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
  await cardPage.goto(base + '/__card');
  await cardPage.evaluate(() => document.fonts.ready);
  await cardPage.screenshot({ path: path.join(SITE, 'og.png') });
  await cardPage.close();
  const problems = [];
  for (const route of ['/', '/grid', '/about', '/incident', '/evidence', '/pilot', '/sample-report']) {
    for (const [width, height] of [[1280, 860], [768, 1024], [390, 844]]) {
      const page = await browser.newPage({ viewport: { width, height } });
      page.on('console', m => { if (m.type() === 'error') problems.push(`${route} ${width}px console: ${m.text()}`); });
      page.on('pageerror', e => problems.push(`${route} ${width}px error: ${e.message}`));
      page.on('requestfailed', r => problems.push(`${route} ${width}px failed request: ${r.url()}`));
      page.on('response', r => { if (r.status() >= 400) problems.push(`${route} ${width}px ${r.status()}: ${r.url()}`); });
      await page.addInitScript(() => { window.__shift = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) window.__shift += e.value; }).observe({ type: 'layout-shift', buffered: true }); });
      await page.goto(base + route);
      if (route === '/') {
        await page.waitForFunction(() => !document.getElementById('run-audit').disabled && /Rejected/.test(document.getElementById('verdict').textContent)
          && document.getElementById('p-check').textContent, null, { timeout: 30000 });
        for (const issue of await interactions(page)) problems.push(`/ ${width}px: ${issue}`);
      }
      const ok = !['/', '/grid'].includes(route) || await page.evaluate(() => document.getElementById('selfcheck').className.includes('ok'));
      if (!ok) problems.push(`${route} ${width}px: in-browser code does not match the Python reference`);
      const fonts = await page.evaluate(async () => { await document.fonts.ready; return [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family); });
      if (!fonts.some(f => f.includes('Archivo'))) problems.push(`${route} ${width}px: Archivo did not load`);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      if (overflow > 0) problems.push(`${route} ${width}px: horizontal overflow ${overflow}px`);
      await page.close();
    }
  }
  await browser.close();
  server.close();
  if (problems.length) { console.error(problems.join('\n')); process.exit(1); }
  console.log('wrote site/og.png; /, /grid, /about and the four evidence pages render at 1280, 768 and 390 px with no console errors, failed requests or overflow; both in-browser self-checks pass; on the home page the load causes no layout shift, Figure 1 is one tab stop, the calculator matches the table, and the tabs and copy button work');
})();
