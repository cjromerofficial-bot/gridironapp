# Current state

As of Dec 7, 2026:
- App version `2026.12.05-8`; service-worker cache `gl-v8`.
- Data covers the 2026 regular season through Week 13.

## Live
- **League:** division standings, league leaders, and the best offenses and defenses.
- **Team pages (32):**
  - **Field:** starter jerseys; tap one for the player. Injured starters are swapped for the next man up.
  - **Playbook:**
    - Offense: identity tags, formation mix, most-run plays, pass rate over expected, motion, play action, RPOs and screens, passing map, run gaps, formation guide.
    - Defense: blitz, pass-rush and box rates, results vs the blitz, formations faced, and where opponents throw and run.
  - **Shares:** target, carry and opportunity share, plus the run/pass split.
  - **Depth & next up:** WR1/2/3 and backups.
  - **Red zone.**
  - **Defense:** individual defenders.
  - **Games & playoffs:** odds, seed distribution, what's at stake next game, remaining schedule, game log.
- **Playoffs:**
  - seeds 1–7 with tiebreakers, Wild Card matchups, teams in the hunt;
  - standings with division and conference records;
  - playoff, division and #1-seed odds from 10,000 simulations;
  - the week's biggest games;
  - a "How the playoffs work" card.
- **Risers & fallers:** QB, RB, WR, TE, DL, LB, DB and team defenses; last 3 games vs the rest of the season.
- **Compare:** two players or two teams.
- **Player sheets:** in team colors, with a weekly trend chart.
- **Learning:** "?" tap-to-explain on every stat term.
- **Install:** PWA on iPhone and Android.

## Known limits
- Personnel groupings and coverage types aren't public for 2026. Formations are defined by QB alignment plus backfield count. Add personnel and coverage when nflverse publishes `pbp_participation_2026`.
- Tiebreakers stop at strength of schedule; anything still tied goes to a coin flip.
- Clinch and elimination checks are conservative, so they can show up later than the NFL's announcements.
- The weekly refresh commits as the GitHub Actions bot. Confirm Vercel deploys those commits after the first Tuesday run.

## Next up (ideas, not started)
1. Matchup previews for every game: scheme vs scheme, injuries, betting line, playoff stakes.
2. Win-probability chart for each game, with the biggest play.
3. Luck meter: actual record vs expected wins from point differential.
4. Fantasy matchup grades from points allowed by position.
5. Next Gen Stats: separation, rushing yards over expected, time to throw.
6. Smaller ideas:
   - a "My team" setting;
   - a glossary page;
   - draft order / tank watch;
   - record-pace trackers;
   - weather and stadium details;
   - shareable comparison cards.
