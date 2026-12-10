"""Build data.json for the Gridiron Lens app from nflverse season data.

Usage: python3 scripts/build.py [raw_dir]   (run from the repo root; writes public/data.json)
         (downloads missing files into raw_dir)
Season: $SEASON if set, else the current NFL season (Sept-Feb counts as that fall's season).
"""
import json, os, sys, urllib.request
import pandas as pd

import datetime as _dt
_now = _dt.date.today()
SEASON = int(os.environ.get("SEASON") or (_now.year if _now.month >= 9 else _now.year - 1))
RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
B = "https://github.com/nflverse/nflverse-data/releases/download/"
FILES = {
    "stats": f"stats_player/stats_player_week_{SEASON}.csv",
    "tstats": f"stats_team/stats_team_week_{SEASON}.csv",
    "snaps": f"snap_counts/snap_counts_{SEASON}.csv",
    "depth": f"depth_charts/depth_charts_{SEASON}.csv",
    "inj": f"injuries/injuries_{SEASON}.csv",
    "roster": f"rosters/roster_{SEASON}.csv",
    "games": "schedules/games.csv",
    "pbp": f"pbp/play_by_play_{SEASON}.csv",
    "teams": "teams/teams_colors_logos.csv",
    "ftn": f"ftn_charting/ftn_charting_{SEASON}.csv",
}
os.makedirs(RAW, exist_ok=True)
def load(k, **kw):
    p = os.path.join(RAW, os.path.basename(FILES[k]))
    if not os.path.exists(p):
        urllib.request.urlretrieve(B + FILES[k], p)
    return pd.read_csv(p, low_memory=False, **kw)

def r1(x): return None if pd.isna(x) else round(float(x), 1)
def i0(x): return 0 if pd.isna(x) else int(round(float(x)))

stats = load("stats"); stats = stats[stats.season_type == "REG"]
tst = load("tstats"); tst = tst[tst.season_type == "REG"]
games = load("games"); games = games[(games.season == SEASON) & (games.game_type == "REG")]
teams_df = load("teams")
roster = load("roster")
snaps = load("snaps"); snaps = snaps[snaps.game_type == "REG"]
inj = load("inj"); inj = inj[inj.season_type == "REG"]
depth = load("depth")
pbp = load("pbp", usecols=["game_id", "play_id", "week", "posteam", "defteam", "yardline_100", "play_type", "rusher_player_id",
                           "receiver_player_id", "passer_player_id", "touchdown", "epa", "success", "fixed_drive",
                           "fixed_drive_result", "drive_inside20", "season_type", "pass_touchdown", "rush_touchdown",
                           "pass", "pass_attempt", "complete_pass", "qb_scramble", "sack", "interception", "fumble_lost",
                           "shotgun", "air_yards", "pass_location", "run_location", "run_gap", "pass_oe", "down",
                           "ydstogo", "wp", "half_seconds_remaining", "yards_gained", "first_down", "two_point_attempt",
                           "qtr", "quarter_seconds_remaining", "time", "desc", "vegas_home_wp", "vegas_home_wpa",
                           "total_home_score", "total_away_score"])
pbp = pbp[pbp.season_type == "REG"]
# "Through week N" = the last week whose games have all been played (a Thursday game alone doesn't count).
_open = games[games.home_score.isna()].week
WEEK = int(_open.min() - 1) if len(_open) else int(games.week.max())
WEEK = max(WEEK, 1)
try:
    ftn = load("ftn")
except Exception as e:  # FTN charting can lag a new season; the playbook tab then shows play-by-play stats only
    print("FTN charting unavailable:", e); ftn = None

# ---------- teams ----------
TEAMS = sorted(tst.team.unique())
tinfo = teams_df.set_index("team_abbr")
teams = {}
# Primary/secondary colour overrides where nflverse's primary isn't the colour fans know the team by.
COLOR_OVERRIDES = {"DEN": ("#FB4F14", "#002244")}
played = games.dropna(subset=["home_score"])
for t in TEAMS:
    r = tinfo.loc[t]
    g = []
    w = l = tie = pf = pa = 0
    for _, x in games[(games.home_team == t) | (games.away_team == t)].sort_values("week").iterrows():
        home = x.home_team == t
        opp = x.away_team if home else x.home_team
        if pd.isna(x.home_score):
            g.append([int(x.week), opp, int(home), None, None]); continue
        s, o = (x.home_score, x.away_score) if home else (x.away_score, x.home_score)
        s, o = int(s), int(o); pf += s; pa += o
        w += s > o; l += s < o; tie += s == o
        g.append([int(x.week), opp, int(home), s, o])
    teams[t] = dict(n=r.team_name, nick=r.team_nick, conf=r.team_conf, div=r.team_division,
                    c1=COLOR_OVERRIDES.get(t, (r.team_color,))[0],
                    c2=COLOR_OVERRIDES.get(t, (None, r.team_color2))[1], rec=[w, l, tie], pf=pf, pa=pa, g=g)

# team-level offense/defense season totals
plays = pbp[pbp.play_type.isin(["pass", "run"])]
for t in TEAMS:
    o = plays[plays.posteam == t]; d = plays[plays.defteam == t]
    ts = tst[tst.team == t]; opp = tst[tst.opponent_team == t]
    gp = ts.game_id.nunique() or 1
    rz = o[o.yardline_100 <= 20]
    drv = pbp[(pbp.posteam == t)].dropna(subset=["fixed_drive"]).groupby(["game_id", "fixed_drive"]).agg(
        in20=("drive_inside20", "max"), res=("fixed_drive_result", "first"))
    rzd = drv[drv.in20 == 1]
    ddrv = pbp[(pbp.defteam == t)].dropna(subset=["fixed_drive"]).groupby(["game_id", "fixed_drive"]).agg(
        in20=("drive_inside20", "max"), res=("fixed_drive_result", "first"))
    drzd = ddrv[ddrv.in20 == 1]
    teams[t]["s"] = dict(
        gp=int(gp),
        pa=int(ts.attempts.sum()), ra=int(ts.carries.sum()),
        py=int(ts.passing_yards.sum()), ry=int(ts.rushing_yards.sum()),
        ptd=int(ts.passing_tds.sum()), rtd=int(ts.rushing_tds.sum()),
        to=int(ts.passing_interceptions.sum() + ts.fumbles_lost_total.sum()),
        sk=int(ts.def_sacks.sum()), dint=int(ts.def_interceptions.sum()),
        tk=int(opp.passing_interceptions.sum() + opp.fumbles_lost_total.sum()),
        ypa=int(opp.passing_yards.sum()), yra=int(opp.rushing_yards.sum()),
        oepa=r1(o.epa.mean() * 100), depa=r1(d.epa.mean() * 100),
        osr=r1(o.success.mean() * 100), dsr=r1(d.success.mean() * 100),
        passr=r1((o.play_type == "pass").mean() * 100),
        rzp=int(len(rz)), rzpassr=r1((rz.play_type == "pass").mean() * 100) if len(rz) else None,
        rzd=int(len(rzd)), rztd=int((rzd.res == "Touchdown").sum()),
        drzd=int(len(drzd)), drztd=int((drzd.res == "Touchdown").sum()),
    )
    # weekly team results with off/def yards and epa
    wk = []
    for _, x in ts.sort_values("week").iterrows():
        op = tst[(tst.game_id == x.game_id) & (tst.team == x.opponent_team)]
        oy = int(x.passing_yards + x.rushing_yards)
        dy = int((op.passing_yards + op.rushing_yards).sum())
        ow = o[o.game_id == x.game_id]; dw = d[d.game_id == x.game_id]
        pa_ = next((gg[4] for gg in teams[t]["g"] if gg[0] == int(x.week)), None)
        tk_ = int(op.passing_interceptions.sum() + op.fumbles_lost_total.sum())
        # [week, off yds, def yds allowed, off EPA/100, def EPA/100 allowed, pass att, carries,
        #  sacks, takeaways, def+ST TDs, safeties, points allowed]
        wk.append([int(x.week), oy, dy, r1(ow.epa.mean() * 100), r1(dw.epa.mean() * 100),
                   int(x.attempts), int(x.carries), r1(x.def_sacks) or 0, tk_,
                   i0(x.def_tds) + i0(x.special_teams_tds), i0(x.def_safeties), pa_])
    teams[t]["wk"] = wk

# ---------- red zone per player per week ----------
rzp = plays[plays.yardline_100 <= 20]
rz_t = rzp[rzp.play_type == "pass"].groupby(["receiver_player_id", "week"]).size()
rz_c = rzp[rzp.play_type == "run"].groupby(["rusher_player_id", "week"]).size()
rz_td = pd.concat([
    rzp[rzp.pass_touchdown == 1].groupby(["receiver_player_id", "week"]).size(),
    rzp[rzp.rush_touchdown == 1].groupby(["rusher_player_id", "week"]).size()]).groupby(level=[0, 1]).sum()
team_rz = rzp.groupby(["posteam", "week", "play_type"]).size()

# ---------- snaps (pfr id -> gsis) ----------
pfr2g = roster.dropna(subset=["pfr_id", "gsis_id"]).set_index("pfr_id").gsis_id.to_dict()
snaps["gid"] = snaps.pfr_player_id.map(pfr2g)
snap_map = {}
for _, x in snaps.dropna(subset=["gid"]).iterrows():
    pct = x.offense_pct if x.offense_snaps >= x.defense_snaps else x.defense_pct
    snap_map[(x.gid, int(x.week))] = round(float(pct) * 100)

# ---------- players ----------
# weekly row fields (documented in index.html as F):
# wk, opp, snap%, cmp, att, pyd, ptd, int, car, ryd, rtd, tgt, rec, recyd, rectd,
# rzTgt, rzCar, rzTD, ppr, tkl, sck, dint, pd, teamPassAtt, teamCarries, teamRzPass, teamRzRun, air, epa
team_wk = tst.set_index(["team", "week"])
players = {}
for pid, grp in stats.groupby("player_id"):
    last = grp.sort_values("week").iloc[-1]
    rows = []
    for _, x in grp.sort_values("week").iterrows():
        wk, tm = int(x.week), x.team
        tw = team_wk.loc[(tm, wk)] if (tm, wk) in team_wk.index else None
        def trz(pt):
            k = (tm, wk, pt)
            return int(team_rz[k]) if k in team_rz.index else 0
        epa = sum(0 if pd.isna(x[c]) else x[c] for c in ["passing_epa", "rushing_epa", "receiving_epa"])
        rows.append([
            wk, x.opponent_team, snap_map.get((pid, wk)),
            i0(x.completions), i0(x.attempts), i0(x.passing_yards), i0(x.passing_tds), i0(x.passing_interceptions),
            i0(x.carries), i0(x.rushing_yards), i0(x.rushing_tds),
            i0(x.targets), i0(x.receptions), i0(x.receiving_yards), i0(x.receiving_tds),
            int(rz_t.get((pid, wk), 0)), int(rz_c.get((pid, wk), 0)), int(rz_td.get((pid, wk), 0)),
            r1(x.fantasy_points_ppr) or 0,
            i0(x.def_tackles_solo) + i0(x.def_tackle_assists), r1(x.def_sacks) or 0, i0(x.def_interceptions),
            i0(x.def_pass_defended),
            int(tw.attempts) if tw is not None else 0, int(tw.carries) if tw is not None else 0,
            trz("pass"), trz("run"), i0(x.receiving_air_yards), r1(epa) or 0, tm,
        ])
    players[pid] = dict(n=last.player_display_name, pos=last.position, t=last.team, w=rows)

ros = roster.sort_values("week").drop_duplicates("gsis_id", keep="last").set_index("gsis_id")
for pid, p in players.items():
    if pid in ros.index:
        r = ros.loc[pid]
        p["j"] = None if pd.isna(r.jersey_number) else int(r.jersey_number)
        p["st"] = r.status
        p["exp"] = None if pd.isna(r.years_exp) else int(r.years_exp)
        p["ht"] = None if pd.isna(r.height) else int(r.height)
        p["wt"] = None if pd.isna(r.weight) else int(r.weight)
        p["col"] = None if pd.isna(r.college) else r.college
        if r.status == "ACT" and r.team in TEAMS: p["t"] = r.team

# ---------- injuries (latest report per team) ----------
inj_latest = {}
for t, g in inj.groupby("team"):
    wk = g.week.max()
    for _, x in g[(g.week == wk) & g.report_status.notna()].iterrows():
        inj_latest[x.gsis_id] = [x.report_status, x.report_primary_injury if isinstance(x.report_primary_injury, str) else "", int(wk)]
for gid, r in ros.iterrows():
    if r.status == "RES": inj_latest.setdefault(gid, ["IR", r.status_description_abbr if isinstance(r.status_description_abbr, str) else "", WEEK])

# ---------- depth charts (latest snapshot per team) ----------
depth["dt"] = pd.to_datetime(depth.dt)
dc = {}
for t, g in depth.groupby("team"):
    if t not in TEAMS: continue
    g = g[g.dt == g.dt.max()]
    out = {}
    for grp_name, gg in g.groupby("pos_grp"):
        key = "st" if grp_name.startswith("Special") else ("def" if " D" in grp_name else "off")
        slots = []
        for (slot, ab), s in gg.groupby(["pos_slot", "pos_abb"]):
            slots.append([ab, [[x.gsis_id if isinstance(x.gsis_id, str) else None, x.player_name]
                               for _, x in s.sort_values("pos_rank").iterrows()]])
        out[key] = dict(f=grp_name, s=slots)
    # whole-position ladders (WR1/WR2/WR3...) use pos_rank across slots
    off = g[g.pos_grp.str.contains("WR|TE") & ~g.pos_grp.str.contains(" D")]
    lad = {}
    for pos in ["QB", "RB", "WR", "TE"]:
        s = off[off.pos_abb == pos].sort_values(["pos_rank", "pos_slot"]).drop_duplicates("player_name")
        lad[pos] = [[x.gsis_id if isinstance(x.gsis_id, str) else None, x.player_name] for _, x in s.iterrows()]
    out["lad"] = lad
    dc[t] = out
    for slots in [out.get("off", {}).get("s", []), out.get("def", {}).get("s", [])]:
        for ab, lst in slots:
            for gid, nm in lst:
                if gid and gid not in players and gid in ros.index:
                    r = ros.loc[gid]
                    players[gid] = dict(n=nm, pos=r.position, t=t, w=[],
                                        j=None if pd.isna(r.jersey_number) else int(r.jersey_number), st=r.status)

# ---------- scheme tendencies and playoff picture ----------
import playbook, playoffs, games as gamesmod
pb, pblg = playbook.build(pbp, ftn, TEAMS)
sched = gamesmod.schedule(games)
fpa = gamesmod.fantasy_allowed(stats, tst)
wp = gamesmod.winprob(pbp, games)
po = playoffs.run(games, {t: (teams[t]["conf"], teams[t]["div"]) for t in TEAMS},
                  sims=int(os.environ.get("SIMS", 10000)))

def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, float) and o != o: return None
    if hasattr(o, "item"): return clean(o.item())
    return o

out = dict(season=SEASON, week=WEEK, built=pd.Timestamp.now().strftime("%Y-%m-%d"),
           depthAsOf=str(depth.dt.max().date()), teams=teams, players=players, inj=inj_latest, dc=dc,
           pb=pb, pblg=pblg, po=po, games=sched, fpa=fpa)
OUT = os.environ.get("OUT", os.path.join("public", "data.json"))
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
with open(OUT, "w") as f:
    json.dump(clean(out), f, separators=(",", ":"), allow_nan=False)
print("players", len(players), "wrote", OUT, os.path.getsize(OUT))
WPOUT = os.path.join(os.path.dirname(OUT) or ".", "wp.json")
with open(WPOUT, "w") as f:
    json.dump(clean(wp), f, separators=(",", ":"), allow_nan=False)
print("win probability for", len(wp), "games, wrote", WPOUT, os.path.getsize(WPOUT))
