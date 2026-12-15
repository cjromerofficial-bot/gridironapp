# Current state

As of Dec 15, 2026:
- App version `2026.12.15-14`; service-worker cache `gl-v14`.
- Data covers the 2026 regular season through Week 13. Week 14 is upcoming; Thursday night is MIN at NE.

## Live
- **Live scores (new Dec 15):** game cards, the game page and the My team card show the live score, quarter and clock, with a line score by quarter.
  - **Primary source: the Vercel function `api/live.mjs`** at https://gridironapp-lake.vercel.app/api/live. It calls API-Sports on request with the Vercel environment variable `APISPORTS_KEY`; Vercel's CDN caches each answer for 30 seconds, so viewers cost about two calls a minute and nothing when nobody is watching. Query strings are refused so the cache can't be bypassed. The service worker never caches `/api/`.
  - **The Cloudflare Worker `gridiron-live` is switched off (Dec 15, at the user's request):** no cron schedule, workers.dev address disabled, and the app no longer calls it. The script, its KV namespace and the `APISPORTS_KEY` secret are still in Cloudflare. `live/worker.js` stays in the repo because `api/live.mjs` imports its parsing code. To turn the Worker back on: re-add the `* * * * *` schedule and enable its workers.dev route.
  - Worker details: at https://gridiron-live.gridironlens.workers.dev. `/live` is the feed; `/health` shows whether the key is set, the last call, calls today, quota left and any error.
  - The Worker runs every minute but only calls API-Sports when it needs to: once each new day, then every `POLL_SECONDS` (set to 60 for the user's Pro plan, 7,500 requests a day; the default of 450 fits the free plan's 100) while a game is live or about to kick off.
  - The result is stored in the KV namespace `gridiron-live` (id `306c5de41fd5413f815bd058c895fcd7`), so many app users cost no extra API calls.
  - The app asks `/api/live?date=<Eastern date>` for each date with games that have kicked off in the last 48 hours but aren't in the nflverse data yet: every minute from 15 minutes before kickoff to 5 hours after, then every 10 minutes until the data refresh includes the game (so Monday night's final stays on screen Tuesday morning). Only while the tab is visible. The function accepts only today or the two days before, and caches a finished or past day for 10 minutes.
  - **Needs the secret `APISPORTS_KEY`**, which the user adds in the Cloudflare dashboard. Until then `/health` reports it missing and the app shows no live scores.
- **League:** a My team card, Week games to watch, division standings, league leaders, and the best offenses and defenses.
- **Games:**
  - The page `#games` has a week picker. Each game card shows the line, win chances and a playoff-swing badge.
  - **Upcoming game preview (`#g-<id>`):**
    - talking points;
    - the line: spread, total, implied score, moneyline win chances and the power-rating spread;
    - playoff stakes: odds now, with a win and with a loss;
    - tale of the tape and the last 5 games for each team.
    - For each side:
      - unit edges by rank;
      - where to attack: pass zones, run lanes, the blitz test, play action, base formation;
      - how the defense lines up;
      - predict the call: situations plus tells.
    - Key injuries and next man up.
    - Fantasy lens with matchup grades.
  - **Finished game recap:**
    - win-probability chart that you can hover or drag;
    - key plays;
    - the winner's lowest win chance and the number of lead changes;
    - against-the-spread and over/under results;
    - team stats and standouts.
- **Team pages (32):**
  - A ☆ "Make this my team" button.
  - A "Next: … matchup preview" link.
  - **Field.**
  - **Playbook:** now includes the "Predict the call" table and tells.
  - **Shares.**
  - **Depth & next up.**
  - **Red zone.**
  - **Defense.**
  - **Games & playoffs:** game log rows link to recaps and previews.
- **Playoffs:** seeds, bracket, odds and standings. The biggest games link to their previews.
- **Fantasy (`#fantasy`):**
  - best and tough matchups by position for the coming week;
  - D/ST streamers;
  - a sortable table of points allowed for the season or the last 4 games.
- **Glossary (`#glossary`):** every "?" term, searchable, by category. Each "?" tip links to its entry.
- **My team:** saved in localStorage. The app opens to that team when there's no hash in the URL. A chip shows in the nav and the team is highlighted on the league page.
- **Risers & fallers, Compare, Player sheets, PWA:** unchanged.

## Known limits
- Personnel groupings and coverage types aren't public for 2026. Formations are defined by QB alignment plus backfield count.
- Injury statuses come from the latest nflverse report. That is current after the Friday-night refresh; earlier in the week it's last week's report (IR is always current).
- nflverse leaves weather empty for future games.
- Win probability is nflfastR's Vegas-adjusted model, from play-by-play that updates nightly. Only scores are live; win probability, key plays and stats arrive with the next nflverse refresh.
- **API-Sports refusals (Dec 15):** calls from the Cloudflare Worker's timer were refused with "Too many requests ... per minute" about 11 times in 12, even on the Pro plan (300 a minute), most likely because API-Sports counts Cloudflare's shared addresses. Refused calls count toward the daily total. That's why polling moved to Vercel. Vercel's calls go through: on Dec 15 every fresh call succeeded and returned Monday night's PIT 9, JAX 27 final with quarter scores, which the app showed on desktop and iPhone.
- The API-Sports response format is confirmed for a finished game (team names, quarter scores, `FT`, week). Live statuses (`Q1`–`OT`, `HT`) and the clock are still unseen; check `/api/live` during the next live game.
- Tiebreakers stop at strength of schedule. Clinch and elimination checks are conservative.

## Next up (ideas, not started)
1. Live win probability during games (would need a play-by-play feed; API-Sports doesn't have one).
2. "Call it" quiz: real plays from a team's season, where you guess run or pass before the snap reveal. Needs play-level data, possibly hosted on Cloudflare R2.
3. Pick'em and prediction tracking, with Cloudflare D1 for saved picks across devices.
4. Luck meter: actual record vs expected wins from point differential.
5. Next Gen Stats: separation, rushing yards over expected, time to throw.
6. Draft order / tank watch; record-pace trackers; shareable comparison cards.
