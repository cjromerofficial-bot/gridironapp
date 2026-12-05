# Gridiron Lens

NFL team and player dashboard: starters on the field, target/carry/opportunity shares, depth charts with likely fill-ins, red-zone usage, risers and fallers, and head-to-head comparisons. Works on phone and desktop.

- `public/index.html` — the whole app (static, no build step). Loads `public/data.json`.
- `public/manifest.webmanifest`, `public/sw.js`, `public/icons/` — make it an installable app (Add to Home Screen / Install) that also opens offline with the last data it loaded.
- `scripts/build.py` — downloads the season's data from [nflverse](https://github.com/nflverse/nflverse-data) and writes `public/data.json`.
- `.github/workflows/refresh-data.yml` — runs `build.py` every Tuesday and commits the new `public/data.json`; Vercel redeploys on that commit. Run it any time from the Actions tab ("Run workflow").

## Deploys

Vercel deploys every push to `main` of this repo automatically, including the
weekly data refresh commits. Make sure the Vercel project's Git connection
(Settings → Git) points at this repo.

## Run locally

    pip install -r scripts/requirements.txt
    python scripts/build.py raw        # SEASON=2025 python scripts/build.py raw  for another season
    python -m http.server -d public   # then open http://localhost:8000

## Deploy

Import the repo in Vercel (Add New → Project → pick it from your GitHub list) with Framework Preset **Other** and no build or install command. Vercel serves `public/` as-is; `.vercelignore` keeps the Python build tooling out of the deploy.
