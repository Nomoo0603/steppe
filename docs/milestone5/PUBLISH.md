# Publishing the public page on Vercel

Authorized by the user on 30 November 2026: a public version of the proof page, without the pilot offers, deployed by the user to their own Vercel account. Other publication, outreach and spending remain unauthorized.

`site/` holds everything that gets served: `index.html` (the public page) and `og.png` (the link-preview image). Nothing else in the repository is served. Regenerate both with:

```sh
python3 scripts/build_proof_page.py
node scripts/build_site_preview.js
```

The public build removes the "private preview" labels and the pilot offers, and adds link-preview tags. Vercel's free Hobby plan is for personal, non-commercial use, so keep the offers off any Hobby deployment.

## Option A: Vercel dashboard (no terminal)

1. On vercel.com, choose Add New, then Project, then import `Nomoo0603/steppe`. Allow the Vercel GitHub app to access this private repository.
2. Leave **Root Directory** at the default (`./`). The repository's `vercel.json` sets the output directory to `site`, so only the public page is served and never the rest of the private repository. Choosing `site` as the Root Directory also works.
3. Deploy. Production deployments come from the production branch, which defaults to `main`. This work is on `claude/charming-hamilton-5p9gwn`, so either merge it into `main` or set that branch as the production branch under Project Settings, Git. Preview deployments of other branches are usually behind Vercel login and are not public.

## Option B: from your Mac

```sh
git fetch origin claude/charming-hamilton-5p9gwn && git checkout claude/charming-hamilton-5p9gwn
cd site && npx vercel deploy --prod
```

Follow the login prompts. Vercel prints the public URL.

## After the first deploy

1. Rebuild with the real address so LinkedIn shows the preview image: `python3 scripts/build_proof_page.py --site-url https://YOUR-PROJECT.vercel.app`. Then commit and redeploy (option A redeploys on push).
2. Open the URL in a private browser window. The status line at the top of the audit console should turn green ("Browser code reproduces the Python Merkle roots, sampler and scheduler exactly").
3. Check the preview card with LinkedIn's Post Inspector.

## Before it goes public

Check 1,836 MW, 1,956 MW and 863 MW against the original articles or ministry data. Have a Mongolian speaker check the tagline.
