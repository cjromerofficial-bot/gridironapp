"""Team scheme tendencies (offense and defense) from nflverse play-by-play joined to FTN charting.

FTN charts every snap: where the QB lines up (under center, shotgun, pistol), how many backs are
in the backfield, motion, play action, RPOs, screens, blitzers and box counts. Personnel groupings
(11/12/21) and coverage shells are not public for the current season, so they are not here.
"""
import numpy as np
import pandas as pd

# Formation families from QB alignment + backfield count.
FORMS = {
    "sg": "Shotgun, 1 back",
    "sg2": "Shotgun, 2 backs",
    "empty": "Empty backfield",
    "uc1": "Under center, 1 back",
    "uc2": "Under center, 2+ backs",
    "pistol": "Pistol",
}
LANES = ["left end", "left tackle", "left guard", "middle", "right guard", "right tackle", "right end"]
DEPTHS = ["short", "mid", "deep"]  # <10, 10-19, 20+ air yards
DIRS = ["left", "middle", "right"]


def _form(qb, nb):
    if qb == "P": return "pistol"
    if qb == "S": return "empty" if nb == 0 else ("sg" if nb == 1 else "sg2")
    if qb == "U": return "uc2" if nb >= 2 else "uc1"
    return None


def r1(x):
    return None if x is None or pd.isna(x) else round(float(x), 1)


def pctm(s):
    """Mean of a 0/1 series as a percentage, None when empty."""
    s = s.dropna()
    return r1(s.mean() * 100) if len(s) else None


def _lane(loc, gap):
    if loc == "middle": return "middle"
    if loc in ("left", "right") and gap in ("end", "tackle", "guard"): return f"{loc} {gap}"
    return None


def _depth(a):
    if pd.isna(a): return None
    return "short" if a < 10 else ("mid" if a < 20 else "deep")


def prepare(pbp, ftn):
    """Scrimmage plays (pass/run, no two-point tries) with FTN columns and derived labels."""
    p = pbp[pbp.play_type.isin(["pass", "run"]) & (pbp.two_point_attempt.fillna(0) == 0)].copy()
    if ftn is not None and len(ftn):
        f = ftn.drop(columns=[c for c in ["week", "season"] if c in ftn.columns])
        p = p.merge(f, left_on=["game_id", "play_id"], right_on=["nflverse_game_id", "nflverse_play_id"], how="left")
    else:
        for c in ["qb_location", "n_offense_backfield", "n_defense_box", "is_no_huddle", "is_motion", "is_play_action",
                  "is_screen_pass", "is_rpo", "is_qb_out_of_pocket", "n_blitzers", "n_pass_rushers"]:
            p[c] = np.nan
    p["form"] = [_form(q, n) for q, n in zip(p.qb_location, p.n_offense_backfield)]
    p["db"] = p["pass"].fillna(0) == 1  # dropbacks incl. sacks and scrambles
    p["att"] = p.pass_attempt.fillna(0) == 1
    p["lane"] = [_lane(l, g) if r else None for l, g, r in zip(p.run_location, p.run_gap, p.play_type == "run")]
    p.loc[p.qb_scramble.fillna(0) == 1, "lane"] = None
    p["depth"] = [_depth(a) if t else None for a, t in zip(p.air_yards, p.att)]
    p["dir"] = np.where(p.att, p.pass_location, None)
    p["expl"] = np.where(p.db, p.yards_gained >= 20, p.yards_gained >= 10)
    has = p.qb_location.notna()
    p["concept"] = None
    run = p.play_type == "run"
    p.loc[run & has, "concept"] = "Run"
    p.loc[p.db & has, "concept"] = "Dropback pass"
    p.loc[p.db & (p.is_rpo == 1), "concept"] = "RPO pass"
    p.loc[run & (p.is_rpo == 1), "concept"] = "RPO run"
    p.loc[p.db & (p.is_play_action == 1), "concept"] = "Play-action pass"
    p.loc[p.db & (p.is_screen_pass == 1), "concept"] = "Screen"
    return p


def _zone_map(q):
    """9 passing zones (depth x direction): [share of attempts %, EPA/100, completion %]."""
    a = q[q.att & q.depth.notna() & q.dir.notna()]
    n = len(a) or 1
    out = {}
    for d in DEPTHS:
        for r in DIRS:
            z = a[(a.depth == d) & (a.dir == r)]
            out[f"{d}-{r}"] = [r1(len(z) / n * 100), r1(z.epa.mean() * 100) if len(z) else None,
                               r1(z.complete_pass.mean() * 100) if len(z) else None]
    return out


def _lanes(q):
    """7 run lanes: [share of designed runs %, yards per carry, success %]."""
    r = q[q.lane.notna()]
    n = len(r) or 1
    return {l: [r1((r.lane == l).sum() / n * 100), r1(r[r.lane == l].yards_gained.mean()) if (r.lane == l).any() else None,
                pctm(r[r.lane == l].success)] for l in LANES}


def _forms(q):
    """Formation families: [share %, pass rate %, EPA/100, success %]."""
    c = q[q.form.notna()]
    n = len(c) or 1
    out = {}
    for k in FORMS:
        z = c[c.form == k]
        out[k] = [r1(len(z) / n * 100), pctm(z.db), r1(z.epa.mean() * 100) if len(z) else None, pctm(z.success)]
    return out


def _top_plays(q, n=8):
    c = q[q.form.notna() & q.concept.notna()].copy()
    if not len(c): return []
    def detail(con, lane, depth):
        if con in ("Run", "RPO run"):
            if not isinstance(lane, str): return ""
            if lane == "middle": return "up the middle"
            side = "inside" if lane.endswith("guard") else "outside"
            return f"{side} {lane.split()[0]}"
        if con == "Screen": return ""
        return {"short": "short", "mid": "intermediate", "deep": "deep"}.get(depth, "sack or scramble")
    c["detail"] = [detail(a, b, x) for a, b, x in zip(c.concept, c.lane, c.depth)]
    c["key"] = c.form + "|" + c.concept + "|" + c["detail"].astype(str)
    total = len(c)
    g = c.groupby("key").agg(n=("epa", "size"), epa=("epa", "mean"), sr=("success", "mean"), yds=("yards_gained", "mean"))
    g = g.sort_values("n", ascending=False).head(n)
    out = []
    for k, x in g.iterrows():
        fm, con, det = k.split("|")
        out.append([fm, con, det, r1(x.n / total * 100), r1(x.epa * 100), r1(x.sr * 100), r1(x.yds)])
    return out


def build(pbp, ftn, teams):
    p = prepare(pbp, ftn)
    out = {}
    lg = {}
    for t in teams:
        o = p[p.posteam == t]
        d = p[p.defteam == t]
        allo = pbp[pbp.posteam == t]
        alld = pbp[pbp.defteam == t]
        odb, ddb = o[o.db], d[d.db]
        ed = o[(o.down <= 2) & o.wp.between(.2, .8) & (o.half_seconds_remaining > 120)]
        fourth = allo[(allo.down == 4) & (allo.ydstogo <= 2) & (allo.yardline_100 <= 60) & allo.wp.between(.1, .9)]
        go = fourth.play_type.isin(["pass", "run"])
        third_o = o[o.down == 3]
        third_d = d[d.down == 3]
        conv = lambda q: pctm((q.first_down.fillna(0) == 1) | (q.touchdown.fillna(0) == 1))
        oatt, datt = o[o.att], d[d.att]
        bl = ddb[ddb.n_pass_rushers > 0]
        off = dict(
            n=int(len(o)),
            passr=pctm(o.db), proe=r1(o.pass_oe.mean()), edp=pctm(ed.db),
            p1=pctm(o[o.down == 1].db), p2=pctm(o[o.down == 2].db), p3=pctm(o[o.down == 3].db),
            sg=pctm(o.shotgun), uc=pctm(o.qb_location.eq("U").astype(float).where(o.qb_location.notna())),
            nohud=pctm(o.is_no_huddle), motion=pctm(o.is_motion),
            pa=pctm(odb.is_play_action), rpo=pctm(o.is_rpo), scr=pctm(oatt.is_screen_pass),
            adot=r1(oatt.air_yards.mean()), deep=pctm((oatt.air_yards >= 20).astype(float).where(oatt.air_yards.notna())),
            oop=pctm(odb.is_qb_out_of_pocket), scrm=pctm(odb.qb_scramble),
            go4=pctm(go) if len(fourth) >= 3 else None,
            c3=conv(third_o), expl=pctm(o.expl.astype(float)),
            pepa=r1(odb.epa.mean() * 100), repa=r1(o[o.play_type == "run"].epa.mean() * 100),
            sack=pctm(odb.sack), ypc=r1(o[o.lane.notna()].yards_gained.mean()),
            paepa=r1(odb[odb.is_play_action == 1].epa.mean() * 100), npaepa=r1(odb[odb.is_play_action == 0].epa.mean() * 100),
            form=_forms(o), zones=_zone_map(o), lanes=_lanes(o), top=_top_plays(o),
        )
        de = dict(
            n=int(len(d)),
            blitz=pctm((bl.n_blitzers > 0).astype(float)), rush=r1(bl.n_pass_rushers.mean()),
            r4=pctm((bl.n_pass_rushers <= 4).astype(float)), r5=pctm((bl.n_pass_rushers >= 5).astype(float)),
            box=r1(d[d.n_defense_box > 0].n_defense_box.mean()),
            stack=pctm((d[d.n_defense_box > 0].n_defense_box >= 8).astype(float)),
            light=pctm((d[d.n_defense_box > 0].n_defense_box <= 6).astype(float)),
            sack=pctm(ddb.sack), oop=pctm(ddb.is_qb_out_of_pocket),
            pepa=r1(ddb.epa.mean() * 100), repa=r1(d[d.play_type == "run"].epa.mean() * 100),
            psr=pctm(ddb.success), rsr=pctm(d[d.play_type == "run"].success),
            bepa=r1(bl[bl.n_blitzers > 0].epa.mean() * 100), nbepa=r1(bl[bl.n_blitzers == 0].epa.mean() * 100),
            paepa=r1(ddb[ddb.is_play_action == 1].epa.mean() * 100),
            c3=conv(third_d), expl=pctm(d.expl.astype(float)), adot=r1(datt.air_yards.mean()),
            ypc=r1(d[d.lane.notna()].yards_gained.mean()),
            to=pctm(((d.interception.fillna(0) == 1) | (d.fumble_lost.fillna(0) == 1)).astype(float)),
            vsform={k: [r1(len(z) / max(1, d.form.notna().sum()) * 100), r1(z.epa.mean() * 100) if len(z) else None]
                    for k in FORMS for z in [d[d.form == k]]},
            zones=_zone_map(d), lanes=_lanes(d),
        )
        out[t] = dict(o=off, d=de)
    # league-wide formation mix and zone averages for comparison
    lg["form"] = _forms(p)
    lg["zones"] = _zone_map(p)
    lg["lanes"] = _lanes(p)
    lg["forms"] = FORMS
    lg["ftn"] = bool(p.qb_location.notna().any())
    return out, lg
