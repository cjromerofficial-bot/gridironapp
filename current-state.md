# Current state

As of Dec 10, 2026:
- App version `2026.12.10-9`; service-worker cache `gl-v9`.
- Data covers the 2026 regular season through Week 13. Week 14 is upcoming; Thursday night is MIN at NE.

## Live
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
- Win probability is nflfastR's Vegas-adjusted model, from play-by-play that updates nightly. Nothing is live during games.
- Tiebreakers stop at strength of schedule. Clinch and elimination checks are conservative.

## Next up (ideas, not started)
1. Live game day via a Cloudflare Worker: scores and live win probability, polled from a public scoreboard feed.
2. "Call it" quiz: real plays from a team's season, where you guess run or pass before the snap reveal. Needs play-level data, possibly hosted on Cloudflare R2.
3. Pick'em and prediction tracking, with Cloudflare D1 for saved picks across devices.
4. Luck meter: actual record vs expected wins from point differential.
5. Next Gen Stats: separation, rushing yards over expected, time to throw.
6. Draft order / tank watch; record-pace trackers; shareable comparison cards.
