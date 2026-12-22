# Website

The public site is the static `site/` folder. Vercel serves it at https://www.steppe.works, with `steppe.works` redirecting to it. `vercel.json` publishes only `site/`; the rest of the repository is never served.

| Page | Source | Built by |
| --- | --- | --- |
| `/` (`site/index.html`) | `scripts/templates/landing.html` | `scripts/build_proof_page.py` |
| `/audit` (`site/audit.html`) | `scripts/templates/proof_of_delivery.html` plus saved evidence | `scripts/build_proof_page.py` |
| `site/og.png` (link preview) | inline in `scripts/build_site_preview.js` | `node scripts/build_site_preview.js` |

Both pages share the nav, footer, palette and fonts in `scripts/templates/shared/`.

## Change the site

1. Edit the template. Never edit `site/*.html` directly.
2. Run `python3 scripts/build_proof_page.py`.
3. Run `node scripts/build_site_preview.js`. It needs Playwright with Chromium, and it also checks both pages at 1280 px and 390 px for console errors and horizontal overflow.
4. Run `python3 -m unittest tests.test_proof_page`. It fails if `site/` is stale, a canonical or preview URL is wrong, a repository link is broken, or an unsupported phrase reappears.

## What it shows

- The audit page's numbers are read from evidence files, never typed in.
- The in-browser Merkle, sampler and scheduler code is checked against the Python reference every time the page loads.
- Saved GPU outputs are marked "real". The lazy-provider and tampering cases, and the whole grid scheduling section, are marked as simulations.

## Deployment

Vercel builds from `main` through its Git integration. A merged pull request deploys. Nothing in this repository deploys manually.

The project has Vercel deployment protection set to cover everything except custom domains, so the `*.vercel.app` hostname may ask visitors to log in. Share the custom domain instead.
