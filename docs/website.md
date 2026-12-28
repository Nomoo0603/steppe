# Website

The public site is the static `site/` folder. Vercel serves it at https://www.steppe.works, with `steppe.works` redirecting to it. `vercel.json` publishes only `site/`; the rest of the repository is never served. `/audit`, where the audit replay used to live, redirects to the home page.

| Page | Source | Built by |
| --- | --- | --- |
| `/` (`site/index.html`) | `scripts/templates/landing.html` plus saved evidence | `scripts/build_proof_page.py` |
| `/grid` (`site/grid.html`) | `scripts/templates/grid.html` plus `evidence/milestone5/grid-flex.json`. Not linked from the home page or footer; the pilot guide links to it. | `scripts/build_proof_page.py` |
| `/about` (`site/about.html`) | `scripts/templates/about.html` | `scripts/build_proof_page.py` |
| Not published: the study results page | `scripts/templates/study.html` plus `data/study-plan.json` and, once runs exist, `steppe agreement --json` output | `scripts/study_plan.py page`, which refuses to write into `site/` |
| `site/og.png` (link preview) | inline in `scripts/build_site_preview.js`, drawn from the bars in `site/index.html` | `node scripts/build_site_preview.js` |
| `site/fonts/` | Archivo and JetBrains Mono, SIL OFL 1.1, licence files alongside | copied by hand; not generated |

All pages share the nav, footer, palette, fonts and logo mark in `scripts/templates/shared/`.

The public contact address is set once, as `CONTACT_EMAIL` in `scripts/build_proof_page.py`. It is a placeholder (`contact@example.com`) until the owner picks an address.

## Change the site

1. Edit the template. Never edit `site/*.html` directly.
2. Run `python3 scripts/build_proof_page.py`.
3. Run `node scripts/build_site_preview.js`. It needs Playwright with Chromium. It redraws `og.png` and checks every page at 1280, 768 and 390 px for console errors, failed requests, horizontal overflow, the self-hosted font and both in-browser self-checks.
4. Run `python3 -m unittest tests.test_proof_page`. It fails if `site/` is stale, a canonical or preview URL is wrong, a repository or site link is broken, an unsupported phrase reappears, a simulation loses its label or a font is loaded from a third party.

## What the home page shows

- **The buyer's question first.** "Test the GPUs you're about to pay for." Two actions only: **Run it yourself** (the replay commands) and **Test your GPUs** (the contact address).

- **Figure 1, the audit.** Each column is one of the 100 requests; bar height is the intent chosen. The reference (saved Apple M2 run) points up and the provider's answers point down. The bars are written into the HTML by the build script from the saved runs, so the figure is readable before any script runs.
- **The audit itself runs in the browser.** On load it seals a random secret, builds the Merkle root of the provider's answers, lets the secret pick 10 answers, verifies each against the root and compares it with the reference. Before that, the page checks its own Merkle and sampling code against vectors computed by `steppe/audit.py` and says so if they differ.
- **Recorded and simulated batches are labelled.** "First GPU run" and "After the fix" are the recorded NVIDIA outputs. "5 faked, simulated" replaces five recorded answers with a guess, a synthetic fault injection, and the figure's source label turns red and says so.
- **Figures 2 and 3** are the saved evidence hashes and the sampling arithmetic from `evidence/milestone5/audit-demo.json`, labelled as arithmetic.
- **The grid page** is a simulation throughout and says so in its title, figure labels and text. Its scheduler is checked against the Python scheduler on load.

## Design

- **Type.** Archivo, a variable grotesque with a width axis: wide (118%) for headlines and verdicts, normal width for reading. JetBrains Mono only for hashes, commands and sample indices. Both are self-hosted (about 120 KB together), so there is no third-party font request.
- **Colour.** Paper `#F2F3EE`, ink `#111A24`, graphite `#4F5964` for secondary text, cobalt `#1F4FD6` for agreement and actions, signal red `#C1351F` for a mismatch or rejection. Every text pair meets WCAG AA (signal red on paper is 4.96:1).
- **Mark.** Seven squares stacked 1, 2, 4: a Merkle tree, which is how Steppe commits to answers, read as a stepped hill. The root square is cobalt.
- **Motion.** One moment: the sampled answers are marked one by one when the audit runs. With reduced motion it completes at once.

Before and after screenshots of the December 2026 redesign, at 1440, 768 and 390 px, are in [docs/website/redesign/](website/redesign/).

## Deployment

Vercel builds from `main` through its Git integration. A merged pull request deploys. Nothing in this repository deploys manually.

The project has Vercel deployment protection set to cover everything except custom domains, so the `*.vercel.app` hostname may ask visitors to log in. Share the custom domain instead.
