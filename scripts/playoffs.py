"""Standings, NFL tiebreakers, current playoff seeds and simulated playoff odds.

Tiebreakers follow the NFL procedure in order, up to strength of schedule; anything still tied
after that is settled by coin flip (the league's later net-points steps are rarely reached).
  Division: head-to-head, division record, common games, conference record, strength of victory, strength of schedule.
  Wild card: best team from each division only, head-to-head (sweep when 3+), conference record,
             common games (4+), strength of victory, strength of schedule.
Odds come from simulating the rest of the season many times. Each game's win chance comes from
the betting spread when nflverse has one, otherwise from an opponent-adjusted point-margin rating
plus home field, with each simulated season drawing its own rating noise.
"""
import math
import random
from collections import defaultdict

import numpy as np
import pandas as pd

SD = 13.5      # points: spread of NFL results around the expected margin
HFA = 1.5      # home-field advantage in points
NOISE = 2.5    # rating uncertainty per simulated season, points


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


class Season:
    def __init__(self, games, meta):
        """games: DataFrame of one regular season. meta: {team: (conf, div)}."""
        self.T = sorted(meta)
        self.ix = {t: i for i, t in enumerate(self.T)}
        self.conf = {t: meta[t][0] for t in self.T}
        self.div = {t: meta[t][1] for t in self.T}
        g = games.sort_values(["week", "gameday", "game_id"]).reset_index(drop=True)
        self.g = g
        self.h = [self.ix[x] for x in g.home_team]
        self.a = [self.ix[x] for x in g.away_team]
        self.week = g.week.astype(int).tolist()
        self.neutral = (g.location.astype(str) == "Neutral").tolist()
        self.done = g.home_score.notna().tolist()
        self.res0 = [None if not d else (1.0 if hs > as_ else 0.0 if hs < as_ else 0.5)
                     for d, hs, as_ in zip(self.done, g.home_score, g.away_score)]
        self.spread = g.spread_line.tolist()
        self.isdiv = [self.div[self.T[h]] == self.div[self.T[a]] for h, a in zip(self.h, self.a)]
        self.isconf = [self.conf[self.T[h]] == self.conf[self.T[a]] for h, a in zip(self.h, self.a)]
        self.games_of = defaultdict(list)  # team idx -> [(game idx, opp idx, is_home)]
        for k, (h, a) in enumerate(zip(self.h, self.a)):
            self.games_of[h].append((k, a, True))
            self.games_of[a].append((k, h, False))
        self.opps = {i: {o for _, o, _ in self.games_of[i]} for i in range(len(self.T))}
        self.rating = self._ratings()

    def _ratings(self):
        n = len(self.T)
        margin = np.zeros(n); cnt = np.zeros(n); opp = [[] for _ in range(n)]
        for k, d in enumerate(self.done):
            if not d: continue
            m = float(self.g.home_score[k] - self.g.away_score[k])
            hfa = 0 if self.neutral[k] else HFA
            h, a = self.h[k], self.a[k]
            margin[h] += m - hfa; margin[a] -= m - hfa; cnt[h] += 1; cnt[a] += 1
            opp[h].append(a); opp[a].append(h)
        mov = np.divide(margin, cnt, out=np.zeros(n), where=cnt > 0)
        r = mov.copy()
        for _ in range(30):  # simple rating system: margin + average opponent rating
            r = mov + np.array([np.mean(r[o]) if o else 0 for o in opp])
            r -= r.mean()
        return r * cnt / (cnt + 4)  # pull early-season ratings toward average

    def p_home(self, k, noise=None):
        s = self.spread[k]
        if s is not None and not pd.isna(s):
            m = float(s)
        else:
            m = self.rating[self.h[k]] - self.rating[self.a[k]] + (0 if self.neutral[k] else HFA)
        if noise is not None:
            m += noise[self.h[k]] - noise[self.a[k]]
        return phi(m / SD)

    # ---------- standings for one set of results ----------
    def table(self, res):
        """res: list of home result (1/0/.5) or None for unplayed. Returns per-team record dicts."""
        n = len(self.T)
        st = [dict(w=0.0, gp=0, dw=0.0, dg=0, cw=0.0, cg=0) for _ in range(n)]
        for k, r in enumerate(res):
            if r is None: continue
            for i, pts in ((self.h[k], r), (self.a[k], 1 - r)):
                s = st[i]; s["w"] += pts; s["gp"] += 1
                if self.isdiv[k]: s["dw"] += pts; s["dg"] += 1
                if self.isconf[k]: s["cw"] += pts; s["cg"] += 1
        for s in st:
            s["pct"] = s["w"] / s["gp"] if s["gp"] else 0
            s["dpct"] = s["dw"] / s["dg"] if s["dg"] else 0
            s["cpct"] = s["cw"] / s["cg"] if s["cg"] else 0
        return st

    def _rec_vs(self, i, opps, res):
        w = g = 0.0
        for k, o, home in self.games_of[i]:
            if o in opps and res[k] is not None:
                w += res[k] if home else 1 - res[k]; g += 1
        return w, g

    def _sov_sos(self, i, res, st):
        won = played = sos = sov = 0.0
        for k, o, home in self.games_of[i]:
            if res[k] is None: continue
            pts = res[k] if home else 1 - res[k]
            sos += st[o]["pct"]; played += 1
            sov += pts * st[o]["pct"]; won += pts
        return (sov / won if won else 0), (sos / played if played else 0)

    def best(self, S, mode, res, st, divrank, rng):
        """The team that wins the tiebreaker among S (all with the same win percentage)."""
        S = list(S)
        if len(S) == 1: return S[0]
        if mode == "wc":  # only the highest-ranked team from each division takes part
            top = {}
            for i in S:
                d = self.div[self.T[i]]
                if d not in top or divrank[i] < divrank[top[d]]: top[d] = i
            R = list(top.values())
            if len(R) < len(S): return self.best(R, mode, res, st, divrank, rng)
        two = len(S) == 2
        Sset = set(S)

        def h2h():
            vals = {}
            for i in S:
                w, g = self._rec_vs(i, Sset - {i}, res)
                vals[i] = (w, g)
            if mode == "wc" and not two:  # applies only if one team beat (or lost to) all the others
                for i in S:
                    if all(self._rec_vs(i, {j}, res)[1] > 0 for j in S if j != i):
                        if all(self._rec_vs(i, {j}, res)[0] == self._rec_vs(i, {j}, res)[1] for j in S if j != i):
                            return {j: (1 if j == i else 0) for j in S}
                for i in S:
                    if all(self._rec_vs(i, {j}, res)[1] > 0 and self._rec_vs(i, {j}, res)[0] == 0 for j in S if j != i):
                        return {j: (0 if j == i else 1) for j in S}
                return None
            if any(g == 0 for _, g in vals.values()): return None
            return {i: w / g for i, (w, g) in vals.items()}

        def common(minimum):
            def f():
                co = set.intersection(*(self.opps[i] for i in S)) - Sset
                if not co: return None
                recs = {i: self._rec_vs(i, co, res) for i in S}
                if any(g < minimum or g == 0 for _, g in recs.values()): return None
                return {i: w / g for i, (w, g) in recs.items()}
            return f

        sv = {i: self._sov_sos(i, res, st) for i in S}
        steps = [h2h]
        if mode == "div":
            steps += [lambda: {i: st[i]["dpct"] for i in S}, common(1), lambda: {i: st[i]["cpct"] for i in S}]
        else:
            steps += [lambda: {i: st[i]["cpct"] for i in S}, common(4)]
        steps += [lambda: {i: sv[i][0] for i in S}, lambda: {i: sv[i][1] for i in S}]
        for step in steps:
            v = step()
            if v is None: continue
            m = max(v.values())
            top = [i for i in S if v[i] >= m - 1e-9]
            if len(top) == 1: return top[0]
            if len(top) < len(S): return self.best(top, mode, res, st, divrank, rng)
        return rng.choice(sorted(S))

    def order(self, S, mode, res, st, divrank, rng):
        out = []
        rest = sorted(S, key=lambda i: -st[i]["pct"])
        while rest:
            p = st[rest[0]]["pct"]
            grp = [i for i in rest if abs(st[i]["pct"] - p) < 1e-9]
            while grp:
                b = self.best(grp, mode, res, st, divrank, rng)
                out.append(b); grp.remove(b); rest.remove(b)
        return out

    def seed(self, res, rng):
        """Returns ({team idx: seed 1-7}, {conf: full order}, {div: order})."""
        st = self.table(res)
        divs = defaultdict(list)
        for i, t in enumerate(self.T): divs[self.div[t]].append(i)
        divorder, divrank = {}, {}
        for d, S in divs.items():
            o = self.order(S, "div", res, st, divrank, rng)
            divorder[d] = o
            for r, i in enumerate(o): divrank[i] = r
        seeds, conforder = {}, {}
        for c in ("AFC", "NFC"):
            winners = [o[0] for d, o in divorder.items() if self.conf[self.T[o[0]]] == c]
            top4 = self.order(winners, "wc", res, st, divrank, rng)
            rest = [i for i, t in enumerate(self.T) if self.conf[t] == c and i not in winners]
            wc = self.order(rest, "wc", res, st, divrank, rng)
            for s, i in enumerate(top4 + wc[:3]): seeds[i] = s + 1
            conforder[c] = top4 + wc
        return seeds, conforder, divorder, st

    # ---------- clinch / elimination (sufficient conditions only) ----------
    def certain(self, st):
        """'z' clinched #1 seed is not attempted; 'y' division, 'x' playoff berth, 'e' eliminated."""
        n = len(self.T)
        left = [sum(1 for k, _, _ in self.games_of[i] if self.res0[k] is None) for i in range(n)]
        cur = [st[i]["w"] for i in range(n)]
        mx = [cur[i] + left[i] for i in range(n)]
        out = {}
        for i, t in enumerate(self.T):
            c, d = self.conf[t], self.div[t]
            rivals = [j for j, u in enumerate(self.T) if self.div[u] == d and j != i]
            others = [j for j, u in enumerate(self.T) if self.conf[u] == c and j != i]
            if all(mx[j] < cur[i] for j in rivals):
                out[t] = "y"; continue
            if sum(1 for j in others if mx[j] >= cur[i]) <= 2:
                out[t] = "x"; continue
            cant_div = any(cur[j] > mx[i] for j in rivals)
            if cant_div and sum(1 for j in others if cur[j] > mx[i]) >= 7:
                out[t] = "e"
        return out


def run(games, meta, sims=10000, seed=7):
    S = Season(games, meta)
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    n = len(S.T)
    seeds_now, order_now, div_now, st_now = S.seed(S.res0, random.Random(1))
    rem = [k for k, r in enumerate(S.res0) if r is None]
    next_week = min((S.week[k] for k in rem), default=None)
    # simulate
    cnt = np.zeros((n, 8))  # seed counts, column 0 = missed playoffs
    first = {}  # each team's next game, so teams on a bye still get "what's at stake"
    for k in rem:
        for i in (S.h[k], S.a[k]): first.setdefault(i, k)
    track = sorted(set(first.values()))
    tw = {k: np.zeros((2, 2, 2)) for k in track}  # [home won?][team: 0 home 1 away][made playoffs?] counts
    for s in range(sims):
        noise = nrng.normal(0, NOISE, n)
        res = list(S.res0)
        for k in rem:
            res[k] = 1.0 if rng.random() < S.p_home(k, noise) else 0.0
        sd, _, _, _ = S.seed(res, rng)
        for i in range(n): cnt[i, sd.get(i, 0)] += 1
        for k in track:
            hw = int(res[k] == 1.0)
            tw[k][hw, 0, int(S.h[k] in sd)] += 1
            tw[k][hw, 1, int(S.a[k] in sd)] += 1
    pr = cnt / sims * 100
    cert = S.certain(st_now)
    out_t = {}
    for i, t in enumerate(S.T):
        p = 100 - pr[i, 0]
        c = cert.get(t, "")
        if c in ("x", "y"): p = 100.0
        if c == "e": p = 0.0
        dv = pr[i, 1:5].sum()
        if c == "y": dv = 100.0
        st = st_now[i]
        out_t[t] = dict(seed=seeds_now.get(i), p=round(p, 1), d=round(dv, 1), b=round(pr[i, 1], 1),
                        sd=[round(x, 1) for x in pr[i, 1:8]], cl=c,
                        dw=st["dw"], dg=st["dg"], cw=st["cw"], cg=st["cg"])
    stakes = []
    for k in track:
        h, a = S.h[k], S.a[k]
        m = tw[k]
        def made(hw, side):
            tot = m[hw, side].sum()
            return m[hw, side, 1] / tot * 100 if tot else None
        ph = S.p_home(k)
        hw_h, hl_h, hw_a, hl_a = made(1, 0), made(0, 0), made(0, 1), made(1, 1)
        for team, idx, win, loss, pw in ((S.T[h], h, hw_h, hl_h, ph), (S.T[a], a, hw_a, hl_a, 1 - ph)):
            if first.get(idx) != k: continue
            if out_t[team]["cl"] in ("x", "y", "e"): win = loss = out_t[team]["p"]
            out_t[team]["nx"] = [S.T[a] if idx == h else S.T[h], int(idx == h), round(pw * 100), S.week[k],
                                 None if win is None else round(win, 1), None if loss is None else round(loss, 1)]
        sw = sum(abs((w or 0) - (l or 0)) for team, w, l in ((S.T[h], hw_h, hl_h), (S.T[a], hw_a, hl_a))
                 if out_t[team]["cl"] == "")
        if S.week[k] == next_week:
            stakes.append([S.week[k], S.T[a], S.T[h], round(ph * 100), round(sw, 1)])
    stakes.sort(key=lambda x: -x[4])
    return dict(sims=sims, week=next_week, t=out_t, big=stakes[:6],
                order={c: [S.T[i] for i in o] for c, o in order_now.items()},
                divs={d: [S.T[i] for i in o] for d, o in div_now.items()},
                rating={t: round(float(S.rating[i]), 1) for i, t in enumerate(S.T)})
