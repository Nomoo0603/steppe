// Record a captioned 4:5 walkthrough of reports/STEPPE-Proof-of-Delivery.html for a LinkedIn post.
// Usage: node scripts/record_linkedin_demo.js <output-dir>
// Needs Playwright (Chromium) and ffmpeg. Everything shown is the real page; the audit runs live.
const { chromium } = require('playwright');
const http = require('http');
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.resolve(process.argv[2] || path.join(ROOT, 'artifacts/linkedin'));
const FRAMES = path.join(OUT, 'frames');
const FPS = 12;

const CAPTION_CSS = `.band .bar small{visibility:hidden}#cap{position:fixed;left:0;right:0;bottom:0;z-index:99;padding:22px 26px 28px;background:rgba(10,17,13,.92);color:#eef2e8;
font:600 25px/1.3 "IBM Plex Sans",system-ui,sans-serif;letter-spacing:-.005em;border-top:3px solid #2b5ca6}
#cap small{display:block;font:500 13px/1.4 "IBM Plex Mono",monospace;letter-spacing:.12em;text-transform:uppercase;color:#a9bcae;margin-bottom:6px}
#end{position:fixed;inset:0;z-index:100;background:#18291f;color:#eef2e8;display:flex;flex-direction:column;justify-content:center;gap:22px;padding:60px}
#end b{font:700 64px/1 Unbounded,sans-serif;letter-spacing:-.04em}#end b span{color:#84c9a3}
#end p{font:500 28px/1.35 "IBM Plex Sans",sans-serif;margin:0}#end i{font:500 15px/1.5 "IBM Plex Mono",monospace;font-style:normal;color:#a9bcae}`;

function serve() {
  return new Promise(resolve => {
    const server = http.createServer((req, res) => {
      const file = path.join(ROOT, 'reports', path.basename(decodeURIComponent(req.url.split('?')[0])));
      if (!fs.existsSync(file)) { res.writeHead(404); return res.end(); }
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      fs.createReadStream(file).pipe(res);
    }).listen(0, '127.0.0.1', () => resolve(server));
  });
}

(async () => {
  fs.rmSync(FRAMES, { recursive: true, force: true });
  fs.mkdirSync(FRAMES, { recursive: true });
  const server = await serve();
  const url = `http://127.0.0.1:${server.address().port}/STEPPE-Proof-of-Delivery.html`;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 720, height: 900 }, deviceScaleFactor: 1.5, colorScheme: 'light' });
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => /ok/.test(document.getElementById('selfcheck').className), null, { timeout: 30000 });
  await page.waitForFunction(() => /ACCEPT|REJECT/.test(document.getElementById('verdict').textContent), null, { timeout: 30000 });
  await page.addStyleTag({ content: CAPTION_CSS });
  await page.evaluate(() => { const d = document.createElement('div'); d.id = 'cap'; document.body.appendChild(d); });

  let n = 0;
  const frame = async () => page.screenshot({ path: path.join(FRAMES, `f${String(n++).padStart(5, '0')}.png`) });
  const hold = async seconds => {
    const first = path.join(FRAMES, `f${String(n).padStart(5, '0')}.png`);
    await frame();
    for (let i = 1; i < Math.round(seconds * FPS); i++) fs.copyFileSync(first, path.join(FRAMES, `f${String(n++).padStart(5, '0')}.png`));
  };
  const caption = (kicker, text) => page.evaluate(([k, t]) => { document.getElementById('cap').innerHTML = (k ? '<small>' + k + '</small>' : '') + t; }, [kicker, text]);
  const scrollTo = async (selector, offset = 0, steps = 14) => {
    const target = await page.evaluate(([s, o]) => document.querySelector(s).getBoundingClientRect().top + scrollY - o, [selector, offset]);
    const start = await page.evaluate(() => scrollY);
    for (let i = 1; i <= steps; i++) {
      const t = i / steps, e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
      await page.evaluate(y => scrollTo(0, y), start + (target - start) * e);
      await frame();
    }
  };
  const setRange = async (id, value) => page.evaluate(([i, v]) => { const el = document.getElementById(i); el.value = v; el.dispatchEvent(new Event('input')); }, [id, value]);
  const recordUntil = async (predicate, maxFrames = 120) => { for (let i = 0; i < maxFrames; i++) { await frame(); if (await page.evaluate(predicate)) break; } };

  await caption('Mongolia · AI compute', 'Mongolia signed MoUs for 863 MW of data centres.');
  await hold(2.6);
  await caption('Mongolia · AI compute', 'Its grid can\'t cover its own winter peak.');
  await hold(2.4);
  await caption('Reported grid figures', 'Projected winter peak: 1,956 MW. Installed: 1,836 MW. Imports fill the gap.');
  await scrollTo('#gridfacts', 40);
  await hold(3.2);
  await caption('The idea', 'So the compute steps aside: batch AI work pauses at a checkpoint for the evening peak…');
  await scrollTo('.flex-panel', 30);
  await hold(1.6);
  for (const v of [4, 5, 6, 7, 8, 9, 10]) { await setRange('f-len', v); await hold(0.35); }
  await caption('The idea', '…and still finishes before its 24-hour deadline.');
  await hold(2.4);
  await caption('A simulated year', 'Every winter evening off, 600 hours a year: 100% of jobs still on time at 70% utilization.');
  await scrollTo('#fleet', 140);
  await hold(3.6);
  await caption('Live audit · real NVIDIA outputs', 'Buyers abroad can check the work: answers are committed before the sample is drawn.');
  await scrollTo('#steps', 60, 16);
  await page.evaluate(() => document.getElementById('run').click());
  await recordUntil(() => /ACCEPT|REJECT/.test(document.getElementById('verdict').textContent) && !/Auditing/.test(document.getElementById('verdict').textContent));
  await hold(2.2);
  await caption('Live audit · real NVIDIA outputs', 'Our own first GPU run had a silent numerical fault. The audit rejects it.');
  await page.evaluate(() => { document.getElementById('batch-fp16').click(); document.getElementById('run').click(); });
  await recordUntil(() => /REJECT/.test(document.getElementById('verdict').textContent));
  await hold(2.6);
  await caption('Next', 'Next: the first certificate from a Mongolian GPU, and one year of hourly grid data.');
  await scrollTo('#certs', 60);
  await hold(3.2);
  await page.evaluate(() => { const e = document.createElement('div'); e.id = 'end'; e.innerHTML = '<b>steppe<span>.</span></b><p>Export intelligence, not electricity.</p><p>Compute that steps aside for Mongolia\'s winter peak, with delivery buyers can verify.</p><i>Grid figures: secondary reporting. Fleet year: simulated workload. Audit: real saved outputs.</i>'; document.body.appendChild(e); });
  await hold(3.4);

  await page.evaluate(() => { document.getElementById('end')?.remove(); document.getElementById('cap')?.remove(); scrollTo(0, 0); });
  await page.screenshot({ path: path.join(OUT, 'steppe-linkedin-cover.png') });
  await browser.close();
  server.close();
  const mp4 = path.join(OUT, 'steppe-linkedin-demo.mp4');
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(FRAMES, 'f%05d.png'),
    '-vf', 'scale=1080:1350:flags=lanczos,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', '21', '-movflags', '+faststart', mp4]);
  fs.rmSync(FRAMES, { recursive: true, force: true });
  console.log(`wrote ${mp4} (${(fs.statSync(mp4).size / 1e6).toFixed(1)} MB, ${(n / FPS).toFixed(1)} s) and the cover image`);
})();
