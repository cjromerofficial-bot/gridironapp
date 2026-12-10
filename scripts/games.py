"""Game-level data: the schedule with betting lines, win-probability charts, and fantasy points allowed.

- schedule(games): every regular-season game with kickoff, venue, lines, rest days, QBs and coaches.
- winprob(pbp): per finished game, the home team's win probability after every play (nflfastR's
  Vegas-adjusted model), the scoring timeline and the plays that swung it most. Written to wp.json,
  which the app loads only when someone opens a game.
- fantasy_allowed(stats, tstats): PPR points each defense gave up to QBs, RBs, WRs and TEs, by week.
"""
import pandas as pd


def _n(x, f=float):
    return None if x is None or pd.isna(x) else f(x)


def schedule(games):
    out = []
    for _, g in games.sort_values(["week", "gameday", "gametime", "game_id"]).iterrows():
        out.append(dict(
            id=g.game_id, w=int(g.week), a=g.away_team, h=g.home_team,
            as_=_n(g.away_score, int), hs=_n(g.home_score, int),
            d=g.gameday, t=g.gametime if isinstance(g.gametime, str) else None,
            sp=_n(g.spread_line), tot=_n(g.total_line), aml=_n(g.away_moneyline, int), hml=_n(g.home_moneyline, int),
            roof=g.roof if isinstance(g.roof, str) else None, temp=_n(g.temp, int), wind=_n(g.wind, int),
            st=g.stadium if isinstance(g.stadium, str) else None, neu=int(g.location == "Neutral"),
            ar=_n(g.away_rest, int), hr=_n(g.home_rest, int), div=int(g.div_game == 1), ot=int(g.overtime == 1),
            aq=g.away_qb_name if isinstance(g.away_qb_name, str) else None,
            hq=g.home_qb_name if isinstance(g.home_qb_name, str) else None,
            ac=g.away_coach if isinstance(g.away_coach, str) else None,
            hc=g.home_coach if isinstance(g.home_coach, str) else None,
        ))
    for g in out:  # "as" is a JS keyword-ish name; keep the JSON key short and safe
        g["as"] = g.pop("as_")
    return out


def _clock(q, qs):
    """Seconds since kickoff from quarter and seconds left in it (overtime is a 10-minute period)."""
    if q <= 4:
        return (q - 1) * 900 + (900 - qs)
    return 3600 + (q - 5) * 600 + (600 - qs)


def winprob(pbp, games):
    done = games.dropna(subset=["home_score"]).set_index("game_id")
    out = {}
    for gid, g in pbp[pbp.game_id.isin(done.index)].groupby("game_id", sort=False):
        g = g.sort_values("play_id")
        g = g[g.qtr.notna() & g.quarter_seconds_remaining.notna()]
        if not len(g):
            continue
        t = [_clock(int(q), int(s)) for q, s in zip(g.qtr, g.quarter_seconds_remaining)]
        g = g.assign(t=t)
        pts = []
        for tt, wp in zip(g.t, g.vegas_home_wp):
            if pd.isna(wp):
                continue
            pts += [int(tt), int(round(wp * 1000))]
        x = done.loc[gid]
        end = int(g.t.max())
        hs, as_ = int(x.home_score), int(x.away_score)
        pts += [end, 1000 if hs > as_ else 0 if hs < as_ else 500]
        # scoring timeline: [t, home score, away score] whenever the score changes
        sc, last = [], (0, 0)
        for tt, h, a in zip(g.t, g.total_home_score, g.total_away_score):
            if pd.isna(h) or pd.isna(a):
                continue
            cur = (int(h), int(a))
            if cur != last:
                sc.append([int(tt), cur[0], cur[1]])
                last = cur
        # biggest swings in the home team's win probability
        k = g[g.vegas_home_wpa.notna() & g.desc.notna() & g.play_type.notna()].copy()
        k["aw"] = k.vegas_home_wpa.abs()
        key = []
        for _, r in k.sort_values("aw", ascending=False).head(4).iterrows():
            key.append([int(r.t), int(r.qtr), r.time if isinstance(r.time, str) else "",
                        r.posteam if isinstance(r.posteam, str) else "", str(r.desc)[:260],
                        round(float(r.vegas_home_wpa) * 100, 1)])
        out[gid] = dict(p=pts, s=sc, k=key)
    return out


POS = {"QB": "QB", "RB": "RB", "FB": "RB", "WR": "WR", "TE": "TE"}


def fantasy_allowed(stats, tstats):
    """{defense: [[week, QB, RB, WR, TE], ...]} of PPR points allowed in each game it played."""
    s = stats[stats.position.isin(POS)].copy()
    s["pg"] = s.position.map(POS)
    g = s.groupby(["opponent_team", "week", "pg"]).fantasy_points_ppr.sum()
    out = {}
    for t, x in tstats.groupby("team"):
        rows = []
        for w in sorted(x.week.unique()):
            rows.append([int(w)] + [round(float(g.get((t, w, p), 0.0)), 1) for p in ["QB", "RB", "WR", "TE"]])
        out[t] = rows
    return out
