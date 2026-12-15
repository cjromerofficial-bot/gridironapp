# Decisions

Newest first. Each entry: date · decision · why.

- **Dec 15, 2026 · Dropped EPA; efficiency is shown in yards (per play, per dropback, per run, per throw).** Why: the user found EPA hard to remember and interpret. Yards are intuitive and still rank teams well.
- **Dec 15, 2026 · Long pages become swipe-card decks with a chart on each card.** Why: the user said the app was too text-heavy and wanted cards or swipes instead of everything on one page, plus more chart variety. Decks use CSS scroll snap (no library); the track height follows the visible cards so short cards leave no gap.
- **Dec 15, 2026 · Chart colors: the team in `--viz` (ink / forge yellow), everyone else gray; categorical hues from the validated palette in a fixed order; pass always blue, run always orange.** Why: one highlight color keeps charts readable on the brand's black-and-yellow look, and the palette passed the color-blind checks on the app's card surfaces (light mode needs direct labels, which every chart has).
- **Dec 15, 2026 · Finished games keep their live-feed score for up to 48 hours, until nflverse has them.** Why: Monday night's PIT–JAX showed no score overnight because the app stopped checking 5 hours after kickoff, and the data refresh is Tuesday morning.
- **Dec 15, 2026 · Cloudflare Worker switched off; Vercel is the only live-score source.** Why: API-Sports refused most Worker calls, and the refusals still counted toward the daily quota. The user asked to turn it off.
- **Dec 15, 2026 · Live scores come from a Vercel function (`/api/live`) cached 30 seconds at the CDN; the Cloudflare Worker stays as a backup.** Why: API-Sports refused almost every call from the Worker's timer. Vercel calls only when someone is watching, from a different network, and needs no extra service.
- **Dec 15, 2026 · The user moved to API-Sports Pro (7,500 requests a day); the Worker polls every 60 seconds during games (`POLL_SECONDS=60`, set in `wrangler.toml`).** Why: the free plan's 7.5-minute updates are too slow to follow a game.
- **Dec 15, 2026 · "Per minute" refusals are retried the next minute instead of waiting 10 minutes.** Why: they come and go regardless of how often the Worker calls.
- **Dec 15, 2026 · Live scores come from API-Sports through a Cloudflare Worker (`gridiron-live`), never straight from the browser.** Why: the API key would be visible in the app's code, and every visitor would spend the 100-a-day free quota. The Worker polls once, caches in KV and serves everyone.
- **Dec 15, 2026 · The Worker polls every 7.5 minutes during games by default (`POLL_SECONDS=450`).** Why: a full Sunday then fits the free plan (about 70 calls). On a paid plan set `POLL_SECONDS=30`.
- **Dec 15, 2026 · The API key is a Worker secret that the user adds in the Cloudflare dashboard.** Why: keys are never pasted into chat or committed.
- **Dec 15, 2026 · Live games match API-Sports to nflverse by team pair and week.** Why: the two sources use different game ids.

- **Dec 10, 2026 · Win probability lives in its own file, `wp.json` (about 450 KB), loaded only when a finished game is opened.** Why: keeps the first load at roughly 1.6 MB.
- **Dec 10, 2026 · Win probability uses nflfastR's Vegas-adjusted model (`vegas_home_wp`).** Why: it's already in the play-by-play and starts from the pregame line, as TV broadcasts do.
- **Dec 10, 2026 · Fantasy matchup grades come from rank in PPR points allowed per position: A is 1st–4th most allowed, B 5th–10th, C 11th–22nd, D 23rd–28th, F 29th–32nd.** Why: simple, and readers can check it. Not adjusted for the opponents each defense has faced.
- **Dec 10, 2026 · "Through week N" means the last fully played week.** Why: a Thursday game alone used to make the app claim the next week.
- **Dec 10, 2026 · Data refreshes Tuesday, Friday night and Sunday morning.** Why: Friday brings the final injury reports; Sunday brings the latest lines. Tuesday's bot commit was confirmed to deploy on Vercel.
- **Dec 10, 2026 · "Predict the call" uses competitive situations only (win probability 5–95%).** Why: garbage time distorts run/pass rates.
- **Dec 10, 2026 · My team is stored in localStorage, with no account.** Why: no backend. Syncing across devices would need something like Cloudflare D1.
- **Dec 10, 2026 · The League page no longer shows point differential next to records.** Why: the user asked to remove it.

- **Dec 5, 2026 · Playoff odds come from simulation.**
  - 10,000 simulated seasons.
  - Each game uses the betting spread when nflverse has one. Otherwise it uses an opponent-adjusted point-margin rating plus 1.5 points for home field, with rating noise in each simulated season.
  - Why: standard and explainable; the build takes about 5 seconds.
- **Dec 5, 2026 · "Clinched" and "Eliminated" only when mathematically certain.** Everything else is shown as odds. Why: simulations can't prove a clinch.
- **Dec 5, 2026 · Formations = QB alignment (FTN charting) + backfield count, giving six families.** Why: personnel and coverage data aren't public for 2026.
- **Dec 5, 2026 · Moved to the `cjromerofficial-bot/gridironapp` repo and the Vercel project `gridironapp`.** Why: the old Vercel project was cloning a different repo, so pushes never deployed.
- **Dec 5, 2026 · Vercel Root Directory must be empty.** It had been set to `scripts`, which `.vercelignore` removes, so deploys said "Ready" but served a 404.
- **Dec 5, 2026 · Commit as Claude.** Why: those commits show as Verified. The user chose this.
- **Dec 5, 2026 · Serve `public/` with Framework Preset "Other".** Why: Vercel kept detecting Python from the build scripts.
- **Dec 5, 2026 · Service worker fetches pages and `data.json` network-first, skipping the HTTP cache.** Why: installed phones were stuck on old versions.
- **Dec 2026 · Branding.**
  - Rugged black and forge yellow, grit textures, hazard stripes.
  - "GL" hexagon logo; Oswald and Sora fonts.
  - Gains green, drops red; player pages in team colors; Denver orange.
  - Why: the user's brand-guideline image. They disliked purple and wanted bright colors.
- **Dec 2026 · Static single-page app plus a weekly GitHub Action; no server, no framework.** Why: free to host, fast, and almost no upkeep.
- **Dec 2026 · nflverse as the data source.** Why: free and open, updated weekly, with play-by-play, snaps, depth charts, injuries and FTN charting in one place.
