// Render site/og.png (the 1200x630 link-preview card) and check both pages in Chromium.
// Usage: node scripts/build_site_preview.js   (needs Playwright with Chromium; no network)
// The card shows the two recorded GPU runs: 100 invalid answers, then 100 of 100 matching the reference.
const { chromium } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');

const SITE = path.resolve(__dirname, '..', 'site');

const CARD = `<!doctype html><html><head><meta charset="utf-8"><style>
body{margin:0;width:1200px;height:630px;background:#14213D;color:#EAF0F6;font-family:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;display:grid;grid-template-columns:1.15fr 1fr;gap:56px;align-items:center;padding:0 72px;box-sizing:border-box}
.mark{font-weight:700;font-size:30px;letter-spacing:-0.03em;margin-bottom:34px;display:flex;align-items:center;gap:12px}
.mark i{width:26px;height:26px;border-radius:6px;background:#EAF0F6;position:relative;display:inline-block}
h1{font-size:58px;line-height:1.04;letter-spacing:-0.035em;margin:0 0 26px;font-weight:700}
p{font-size:24px;line-height:1.4;color:#B8C4D8;margin:0}
.url{margin-top:30px;font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:20px;color:#8DB8FF}
.panel{background:#1B2B4D;border-radius:18px;padding:30px}
.panel h3{margin:0 0 4px;font-size:21px}
.panel small{display:block;color:#9FB0CC;font-size:16px;margin-bottom:12px}
.cells{display:grid;grid-template-columns:repeat(20,1fr);gap:4px;margin-bottom:26px}
.cells i{aspect-ratio:1;border-radius:2px}
.bad i{background:#E03B52}.ok i{background:#3D7BEB}
.cells:last-child{margin-bottom:0}
</style></head><body>
<div><div class="mark">steppe</div>
<h1>A rented GPU returned 100 wrong answers. Nothing crashed.</h1>
<p>An open-source check that AI inference on other people's hardware reproduces a trusted reference.</p>
<div class="url">steppe.works</div></div>
<div class="panel"><h3>First run, FP16 attention</h3><small>0 of 100 valid, no error raised</small><div class="cells bad">${'<i></i>'.repeat(100)}</div>
<h3>After the fix</h3><small>100 of 100 match the reference, 8 runs</small><div class="cells ok">${'<i></i>'.repeat(100)}</div></div>
</body></html>`;

function serve() {
  return new Promise(resolve => {
    const server = http.createServer((req, res) => {
      let p = req.url.split('?')[0].split('#')[0];
      if (p === '/') p = '/index.html'; else if (!path.extname(p)) p += '.html';
      const file = path.join(SITE, path.basename(p));
      if (!fs.existsSync(file)) { res.writeHead(404); return res.end('not found'); }
      res.writeHead(200, { 'Content-Type': file.endsWith('.png') ? 'image/png' : 'text/html; charset=utf-8' });
      fs.createReadStream(file).pipe(res);
    }).listen(0, '127.0.0.1', () => resolve(server));
  });
}

(async () => {
  const browser = await chromium.launch();
  const card = await browser.newPage({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 });
  await card.setContent(CARD);
  await card.screenshot({ path: path.join(SITE, 'og.png') });
  const server = await serve();
  const base = `http://127.0.0.1:${server.address().port}`;
  const problems = [];
  for (const route of ['/', '/audit']) {
    for (const [width, height] of [[1280, 860], [390, 844]]) {
      const page = await browser.newPage({ viewport: { width, height } });
      page.on('console', m => { if (m.type() === 'error') problems.push(`${route} ${width}px console: ${m.text()}`); });
      page.on('pageerror', e => problems.push(`${route} ${width}px error: ${e.message}`));
      await page.goto(base + route);
      if (route === '/audit') {
        await page.waitForFunction(() => /ACCEPT|REJECT/.test(document.getElementById('verdict').textContent), null, { timeout: 30000 });
        const ok = await page.evaluate(() => document.getElementById('selfcheck').className.includes('ok'));
        if (!ok) problems.push(`/audit ${width}px: in-browser code does not match the Python reference`);
      }
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      if (overflow > 0) problems.push(`${route} ${width}px: horizontal overflow ${overflow}px`);
      await page.close();
    }
  }
  await browser.close();
  server.close();
  if (problems.length) { console.error(problems.join('\n')); process.exit(1); }
  console.log('wrote site/og.png; both pages render at 1280px and 390px with no console errors or overflow');
})();
