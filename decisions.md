# Decisions

Newest first. Each entry: date · decision · why.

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
