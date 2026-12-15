# Gridiron Lens

NFL team and player dashboard: starters on the field, target/carry/opportunity shares, depth charts with likely fill-ins, red-zone usage, each team's playbook tendencies (formations, play action, RPOs, where they throw and run, blitz and box rates), the playoff picture with simulated odds, a preview and recap for every game (matchup edges, play-call tendencies, injuries and next man up, the betting line, playoff stakes, talking points, win-probability charts), fantasy matchup grades, risers and fallers, head-to-head comparisons and a searchable glossary. Works on phone and desktop.

- `public/index.html` — the whole app (static, no build step). Loads `public/data.json`, plus `public/wp.json` (win probability by play) when a finished game is opened.
- `public/manifest.webmanifest`, `public/sw.js`, `public/icons/` — make it an installable app (Add to Home Screen / Install) that also opens offline with the last data it loaded.
- `scripts/build.py` — downloads the season's data from [nflverse](https://github.com/nflverse/nflverse-data) and writes `public/data.json`.
- `scripts/playbook.py` — team scheme tendencies from play-by-play joined to FTN snap charting.
- `scripts/games.py` — the schedule with betting lines, win-probability charts and key plays for finished games, and fantasy points each defense allows by position.
- `scripts/playoffs.py` — standings with NFL tiebreakers, current seeds, and playoff odds from simulating the rest of the season (`SIMS=` sets how many; default 10,000).
- `api/live.mjs` — Vercel function serving live scores at `/api/live` (needs the Vercel environment variable `APISPORTS_KEY`).
- `live/worker.js`, `live/wrangler.toml` (switched off; its parsing code is shared with `api/live.mjs`) — Cloudflare Worker `gridiron-live` that polls API-Sports for live scores and serves them at https://gridiron-live.gridironlens.workers.dev/live (status at `/health`). Needs the Worker secret `APISPORTS_KEY`. Deploy with `npx wrangler deploy` from `live/`.
- `.github/workflows/refresh-data.yml` — runs `build.py` on Tuesdays (after Monday night), Friday nights (final injury reports) and Sunday mornings (latest lines), and commits `public/data.json` and `public/wp.json`; Vercel redeploys on that commit. Run it any time from the Actions tab ("Run workflow").

## Deploys

Vercel deploys every push to `main` of this repo automatically, including the
weekly data refresh commits. Make sure the Vercel project's Git connection
(Settings → Git) points at this repo and its Root Directory is left empty.

## Run locally

    pip install -r scripts/requirements.txt
    python scripts/build.py raw        # SEASON=2025 python scripts/build.py raw  for another season
    python -m http.server -d public   # then open http://localhost:8000

## Deploy

Import the repo in Vercel (Add New → Project → pick it from your GitHub list) with Framework Preset **Other** and no build or install command. Vercel serves `public/` as-is; `.vercelignore` keeps the Python build tooling out of the deploy.
