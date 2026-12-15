# Gridiron Lens

NFL dashboard for fans and fantasy players: teams, starters, shares, depth, playbook tendencies, playoff odds, risers and fallers, comparisons. Phone and desktop; installs as a PWA.

Start each session by reading `current-state.md`. End it by updating `current-state.md` and `decisions.md`.

## Layout
- `public/index.html`: the whole app (vanilla JS, SVG charts, no build step). Loads `public/data.json`; game recaps lazy-load `public/wp.json`.
- Routes: `#league`, `#games[-N]`, `#g-<game_id>`, `#playoffs`, `#fantasy`, `#risers`, `#compare`, `#glossary[-key]`, `#t-XX-<tab>`, `#p-<id>`.
- `public/sw.js`, `public/manifest.webmanifest`, `public/icons/`: PWA.
- `scripts/build.py`: downloads nflverse data and writes `public/data.json`.
- `scripts/playbook.py`: scheme tendencies (play-by-play + FTN charting).
- `scripts/games.py`: schedule + betting lines, win probability and key plays (`public/wp.json`), fantasy points allowed.
- `scripts/playoffs.py`: standings, NFL tiebreakers, playoff simulation.
- `api/live.mjs`: Vercel function for live scores (`/api/live`), using the Vercel env var `APISPORTS_KEY` (set by the user) and the parser in `live/worker.js`.
- `live/worker.js`: backup Cloudflare Worker `gridiron-live` (live scores from API-Sports, cached in KV). App reads https://gridiron-live.gridironlens.workers.dev/live; status at `/health`. The `APISPORTS_KEY` secret is set by the user in the Cloudflare dashboard.
- `.github/workflows/refresh-data.yml`: rebuilds Tue 14:23, Fri 23:23 and Sun 14:53 UTC.

## Commands
- Build data: `pip install -r scripts/requirements.txt && python scripts/build.py raw`. Use `SIMS=500` for a fast test run, or `SEASON=2025` for another season.
- Run locally: `python -m http.server -d public`, then open http://localhost:8000.

## Rules
- Every app release: bump `APPV` in `public/index.html` and `VERSION` in `public/sw.js`, or installed phones keep the old copy.
- After pushing: confirm the Vercel deploy, then load https://gridironapp-lake.vercel.app.
- Republish the Claude-hosted copy too: https://claude.ai/artifact/YTXR3xRZsqxZnYkx1L5Jcw.
- Vercel project `gridironapp`: Framework Preset "Other", Root Directory empty, serves `public/` (set in `vercel.json`).
- Commit as Claude (`noreply@anthropic.com`) so commits show as Verified.
- Brand:
  - black and forge yellow `#FFD100`, grit textures, hazard stripes;
  - Oswald + Sora fonts;
  - gains green, drops red;
  - player pages in team colors; Denver is orange (`COLOR_OVERRIDES` in `build.py`).
- Every stat term gets a "?" explanation: add it to `GLOSS` and `QPAT` in `index.html`.
- Check UI changes with Playwright on desktop, iPhone and dark mode, with no console errors.
- Never ask for API tokens in chat.
