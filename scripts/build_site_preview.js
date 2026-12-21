// Check the public proof page (site/audit.html) in Chromium (desktop and phone). site/og.png now matches the landing page and is not generated here.
// Usage: node scripts/build_site_preview.js   (needs Playwright with Chromium)
const { chromium } = require('playwright');
const http = require('http'); const fs = require('fs'); const path = require('path');
const SITE = path.resolve(__dirname, '..', 'site');
(async () => {
  const server = await new Promise(r => { const s = http.createServer((q, res) => { const f = path.join(SITE, path.basename(q.url.split('?')[0]) || 'index.html'); if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(200, {'Content-Type':'text/html'}); return fs.createReadStream(path.join(SITE,'index.html')).pipe(res); } res.writeHead(200); fs.createReadStream(f).pipe(res); }).listen(0, '127.0.0.1', () => r(s)); });
  const url = `http://127.0.0.1:${server.address().port}/audit.html`;
  const b = await chromium.launch(); const errors = [];
  for (const [w, h, name] of [[1280, 900, 'desk'], [390, 844, 'phone']]) {
    const p = await b.newPage({ viewport: { width: w, height: h } });
    p.on('pageerror', e => errors.push(name + ': ' + e.message)); p.on('console', m => { if (m.type() === 'error') errors.push(name + ': ' + m.text()); });
    await p.goto(url, { waitUntil: 'networkidle' });
    await p.waitForFunction(() => /ok|bad/.test(document.getElementById('selfcheck').className), null, { timeout: 30000 });
    await p.waitForFunction(() => /ACCEPT|REJECT/.test(document.getElementById('verdict').textContent), null, { timeout: 30000 });
    console.log(name, JSON.stringify(await p.evaluate(() => ({ self: document.getElementById('selfcheck').className, overflow: document.documentElement.scrollWidth - innerWidth, offers: !!document.getElementById('offer'), sections: [...document.querySelectorAll('section')].map(s => s.id) }))));
  }
  console.log('errors', JSON.stringify(errors)); await b.close(); server.close();
})();
