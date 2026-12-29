# Website

The public site is the static `site/` folder. Vercel serves it at https://www.steppe.works, with `steppe.works` redirecting to it. `vercel.json` publishes only `site/`; the rest of the repository is never served. `/audit`, where the audit replay used to live, redirects to the home page.

| Page | Source | Built by |
| --- | --- | --- |
| `/` (`site/index.html`) | `scripts/templates/landing.html` plus saved evidence | `scripts/build_proof_page.py` |
| `/grid` (`site/grid.html`) | `scripts/templates/grid.html` plus `evidence/milestone5/grid-flex.json`. Not linked from the home page or footer; the pilot guide links to it. | `scripts/build_proof_page.py` |
| `/about` (`site/about.html`) | `scripts/templates/about.html` | `scripts/build_proof_page.py` |
| `/incident`, `/evidence`, `/pilot`, `/sample-report` | `docs/fp16-attention-incident.md`, `docs/claims-and-evidence.md`, `docs/pilot/README.md` and `docs/pilot/reference-report.md`, rendered into `scripts/templates/doc.html`. The title, description and buyer-facing lead of each are in `DOC_PAGES` in the build script; everything under the lead is the doc. | `scripts/doc_pages.py`, called by `scripts/build_proof_page.py` |
| `site/sitemap.xml`, `site/robots.txt` | the route list `ROUTES` in the build script | `scripts/build_proof_page.py` |
| Not published: the study results page | `scripts/templates/study.html` plus `data/study-plan.json` and, once runs exist, `steppe agreement --json` output | `scripts/study_plan.py page`, which refuses to write into `site/` |
| `site/og.png` (link preview) | inline in `scripts/build_site_preview.js`, drawn from the bars in `site/index.html` | `node scripts/build_site_preview.js` |
| `site/fonts/` | Archivo and JetBrains Mono, SIL OFL 1.1, licence files alongside | copied by hand; not generated |

All pages share the nav, footer, palette, fonts and logo mark in `scripts/templates/shared/`.

The public contact address is set once, as `CONTACT_EMAIL` in `scripts/build_proof_page.py`. The build refuses a placeholder address on a reserved domain such as `example.com`, so one cannot reach the live site.

GitHub is where the code lives, not where the proof is read. The top menu has no GitHub link; the footer and Run it yourself keep one. The home and About pages link the evidence pages, not GitHub files. No page shows star, fork, user or download counts, and tests enforce both.

## Evidence pages

The incident report, the claims table, the pilot guide and the sample report are pages on the site, so a visitor can read the evidence without opening GitHub. The Markdown in `docs/` stays the one source: edit the doc, rebuild, and the page follows.

- Links between these four docs become links between their pages. Other repository links, and inline code that names a repository file, link to that file on GitHub, so a reader can check a claim. A link that resolves to nothing stops the build.
- A doc line that ends with `<!-- site:omit -->` stays in the repository but is left off the website. It is used only for statements the site must not make: who has not used the project yet (AGENTS.md) and pointers to the unpublished study; a test holds it to that.
- A test checks that every line of each doc, apart from those marked lines, appears on its page, so no limit, date or caveat is lost.

## Change the site

1. Edit the template. Never edit `site/*.html` directly.
2. Run `python3 scripts/build_proof_page.py`.
3. Run `node scripts/build_site_preview.js`. It needs Playwright with Chromium. It redraws `og.png` and checks every page at 1280, 768 and 390 px for console errors, failed requests, horizontal overflow, the self-hosted font and both in-browser self-checks.
4. Run `python3 -m unittest tests.test_proof_page`. It fails if `site/` is stale, a canonical or preview URL is wrong, a repository or site link is broken, an unsupported phrase reappears, a simulation loses its label or a font is loaded from a third party.

## What the home page shows

- **The buyer's question first.** "Test the GPUs you're about to pay for." Two actions only: **Test your GPUs**, the main one in the hero and the nav's button, and **Run it yourself** (the replay commands) second. Test your GPUs scrolls to the section that explains the test. Nothing opens an email by surprise: that section shows the address, a **Write an email** button (the email starts with the provider, GPU type, model and dates to fill in) and **Copy address**.

- **Figure 1, the audit.** Each column is one of the 100 requests; bar height is the intent chosen. The reference (saved Apple M2 run) points up and the provider's answers point down. The bars are written into the HTML by the build script from the saved runs, so the figure is readable before any script runs.
- **The audit itself runs in the browser.** On load it seals a random secret, builds the Merkle root of the provider's answers, lets the secret pick 10 answers, verifies each against the root and compares it with the reference. Before that, the page checks its own Merkle and sampling code against vectors computed by `steppe/audit.py` and says so if they differ.
- **Recorded and simulated batches are labelled.** "First GPU run" and "After the fix" are the recorded NVIDIA outputs. "5 faked, simulated" replaces five recorded answers with a guess, a synthetic fault injection, and the figure's source label turns red and says so.
- **Figures 2 and 3** are the saved evidence hashes and the sampling arithmetic from `evidence/milestone5/audit-demo.json`, labelled as arithmetic.
- **The grid page** is a simulation throughout and says so in its title, figure labels and text. Its scheduler is checked against the Python scheduler on load.

## Interactions

Four small interactions, each of which explains something about the product. Nothing loops or plays on its own.

- **Inspect any answer (Figure 1).** Hover, tap or drag across the plot, or tab to it once and use the arrow keys, Home, End, Page Up and Page Down. A fixed-height line under the plot shows that request's text, the reference answer and the provider's answer. The 100 columns are one tab stop: the script adds a single slider over the plot, and screen readers hear each request through its value text.
- **Switching runs (Figure 1).** The provider bars move to their new heights once, in 320 ms. Then the audit reveals its sampled markers one by one and gives its verdict. The audit that fills the figure on load runs without animation.
- **Try your own numbers (Figure 3).** Two sliders choose the batch size and the share of wrong answers. The answers are computed at build time in `scripts/build_proof_page.py` with the same hypergeometric formula and rounding as the table (`steppe.audit.required_sample`), and a test checks them against every table row. The table is the fallback without JavaScript.
- **Run it yourself.** "Failed run" and "Fixed run" tabs, and a button that copies the active tab's commands. Without JavaScript both runs show.

All of them work with a keyboard. With reduced motion, the bars and markers change at once. A class set in the page head before first paint reserves room for the JavaScript-only controls, so loading the page causes no layout shift. `node scripts/build_site_preview.js` uses each interaction at 1280, 768 and 390 px and fails if any misbehaves.

## Design

- **Type.** Archivo, a variable grotesque with a width axis: wide (118%) for headlines and verdicts, normal width for reading. JetBrains Mono only for hashes, commands and sample indices. Both are self-hosted (about 120 KB together), so there is no third-party font request.
- **Colour.** Paper `#F2F3EE`, ink `#111A24`, graphite `#4F5964` for secondary text, cobalt `#1F4FD6` for agreement and actions, signal red `#C1351F` for a mismatch or rejection. Every text pair meets WCAG AA (signal red on paper is 4.96:1).
- **Mark.** Seven squares stacked 1, 2, 4: a Merkle tree, which is how Steppe commits to answers, read as a stepped hill. The root square is cobalt.
- **Surfaces and lines.** Figure 1 is the one instrument on the page: a lighter panel (`#FAFBF7`) with a 1px border, a 12px radius and the only shadow on the site. Its toolbar holds the run picker, Run the audit and the verdict; the protocol hashes, the 1,000-audit test and the sampled answers sit in one "How this audit works" disclosure. The calculator and the terminal reuse the panel shape without the shadow. Heavy ink is kept for headlines, bars and primary buttons; every other line is a 1px hairline.
- **Steps.** Squares on a line, after the mark: vertical for the incident timeline, horizontal for Figure 2's chain from data to verdict.
- **Type scale.** 13, 15, 17 and 19 px for text (`--t-xs`, `--t-sm`, body, `--t-md`), then the display sizes.
- **Controls.** The run picker is a segmented control whose white thumb slides to the chosen run; the calculator's sliders fill in cobalt up to the thumb; the terminal has tabs and a copy button in its title bar. Each has hover, pressed, focus and disabled states.
- **Motion.** Only in answer to an action: the run picker's thumb and the provider bars move once when the run changes, then the sampled answers are marked one by one. With reduced motion each change completes at once.

Before and after screenshots of the December 2026 redesign, at 1440, 768 and 390 px, are in [docs/website/redesign/](website/redesign/).

## Deployment

Vercel builds from `main` through its Git integration. A merged pull request deploys. Nothing in this repository deploys manually.

The project has Vercel deployment protection set to cover everything except custom domains, so the `*.vercel.app` hostname may ask visitors to log in. Share the custom domain instead.
