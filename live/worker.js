// Gridiron Lens live scores: a Cloudflare Worker between the app and API-Sports.
//
// - A cron trigger runs every minute. It calls API-Sports only when a game is on (or about to start),
//   at most once every POLL_SECONDS, and keeps the latest scoreboard in KV. Any number of app users
//   then read that copy, so they cost no API requests.
// - GET /live    the scoreboard: { updated, polled, games: [{ a, h, as, hs, st, clock, q, ts, wk }], error }
// - GET /health  polling status: last call, calls today, quota left, last error. No key is ever returned.
//
// Settings (Cloudflare dashboard → Workers → gridiron-live → Settings → Variables and secrets):
//   APISPORTS_KEY  secret: your API-Sports key (required)
//   POLL_SECONDS   seconds between API calls while games are live (default 450, which fits the free
//                  plan's 100 requests a day on a full Sunday; 60 is set for the Pro plan)
//   SEASON         NFL season year (default: this fall's)
const API = 'https://v1.american-football.api-sports.io';
const LIVE = new Set(['Q1', 'Q2', 'HT', 'Q3', 'Q4', 'OT', 'BT']);
const DONE = new Set(['FT', 'AOT', 'CANC', 'PST', 'AWD', 'ABD']);

// API-Sports full team names → nflverse abbreviations used by the app.
const TEAMS = {
  'Arizona Cardinals': 'ARI', 'Atlanta Falcons': 'ATL', 'Baltimore Ravens': 'BAL', 'Buffalo Bills': 'BUF',
  'Carolina Panthers': 'CAR', 'Chicago Bears': 'CHI', 'Cincinnati Bengals': 'CIN', 'Cleveland Browns': 'CLE',
  'Dallas Cowboys': 'DAL', 'Denver Broncos': 'DEN', 'Detroit Lions': 'DET', 'Green Bay Packers': 'GB',
  'Houston Texans': 'HOU', 'Indianapolis Colts': 'IND', 'Jacksonville Jaguars': 'JAX', 'Kansas City Chiefs': 'KC',
  'Las Vegas Raiders': 'LV', 'Los Angeles Chargers': 'LAC', 'Los Angeles Rams': 'LA', 'Miami Dolphins': 'MIA',
  'Minnesota Vikings': 'MIN', 'New England Patriots': 'NE', 'New Orleans Saints': 'NO', 'New York Giants': 'NYG',
  'New York Jets': 'NYJ', 'Philadelphia Eagles': 'PHI', 'Pittsburgh Steelers': 'PIT', 'San Francisco 49ers': 'SF',
  'Seattle Seahawks': 'SEA', 'Tampa Bay Buccaneers': 'TB', 'Tennessee Titans': 'TEN', 'Washington Commanders': 'WAS',
};
const NICK = Object.fromEntries(Object.entries(TEAMS).map(([n, a]) => [n.split(' ').pop().toLowerCase(), a]));
export const abbr = name => {
  if (!name) return null;
  if (TEAMS[name]) return TEAMS[name];
  return NICK[String(name).trim().split(' ').pop().toLowerCase()] || null;
};

// Calendar date in US Eastern time, which is how the NFL schedules its days.
export const etDate = ms => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(ms));
const season = (env, ms) => Number(env.SEASON) || (() => { const d = new Date(ms); return d.getUTCMonth() >= 8 ? d.getUTCFullYear() : d.getUTCFullYear() - 1; })();

export function simplify(json) {
  const out = [];
  for (const g of json?.response || []) {
    const a = abbr(g?.teams?.away?.name), h = abbr(g?.teams?.home?.name);
    if (!a || !h) continue;
    const st = g?.game?.status?.short || null;
    const sc = side => g?.scores?.[side] || {};
    const qs = side => ['quarter_1', 'quarter_2', 'quarter_3', 'quarter_4', 'overtime'].map(k => sc(side)[k] ?? null);
    const wk = parseInt(String(g?.game?.week || '').replace(/\D+/g, ''), 10);
    out.push({
      a, h, st, clock: g?.game?.status?.timer ?? null,
      as: sc('away').total ?? null, hs: sc('home').total ?? null,
      q: { a: qs('away'), h: qs('home') },
      ts: g?.game?.date?.timestamp ? g.game.date.timestamp * 1000 : null,
      wk: Number.isFinite(wk) ? wk : null, stage: g?.game?.stage || null,
    });
  }
  return out;
}

const errText = e => !e || (Array.isArray(e) && !e.length) ? null : typeof e === 'string' ? e : Object.values(e).join(' ');

// Decide whether this minute should spend an API request.
export function shouldPoll(state, now, env) {
  const poll = Math.max(15, Number(env.POLL_SECONDS) || 450) * 1000;
  const today = etDate(now);
  const live = (state?.games || []).some(g => LIVE.has(g.st));
  // Learn each new day's schedule (a game still running past midnight keeps its day).
  if (!state || (state.date !== today && !live)) return 'new day';
  if (state.blocked && now < state.blocked) return null;  // the daily quota ran out: wait
  const since = now - (state.polled || 0);
  if (state.error && since >= (state.blocked ? 0 : 15 * 60e3)) return 'retry';   // e.g. the key was just added
  const games = state.games || [];
  const soon = games.some(g => g.st === 'NS' && g.ts && g.ts - now < 10 * 60e3 && now - g.ts < 5 * 3600e3);
  if ((live || soon) && since >= poll) return live ? 'live' : 'kickoff';
  if (!live && !soon && games.some(g => !DONE.has(g.st)) && since >= 4 * 3600e3) return 'refresh';
  return null;
}

// The account's plan and usage from API-Sports' /status endpoint (which doesn't count against the
// quota), kept to help explain errors. Personal details in that response are dropped.
async function account(env, fetchImpl) {
  try {
    const r = await fetchImpl(`${API}/status`, { headers: { 'x-apisports-key': env.APISPORTS_KEY } });
    const j = await r.json();
    const res = Array.isArray(j?.response) ? j.response[0] : j?.response;
    return { http: r.status, errors: errText(j?.errors), plan: res?.subscription?.plan ?? null,
      active: res?.subscription?.active ?? null, ends: res?.subscription?.end ?? null,
      requestsToday: res?.requests?.current ?? null, dailyLimit: res?.requests?.limit_day ?? null };
  } catch (e) { return { error: String(e && e.message || e).slice(0, 120) }; }
}

export async function poll(env, now, fetchImpl = fetch) {
  const prev = JSON.parse((await env.LIVE.get('state')) || 'null');
  const why = shouldPoll(prev, now, env);
  if (!why) return { skipped: true };
  const day = why === 'new day' ? etDate(now) : prev.date;
  const state = { ...(prev && prev.date === day ? prev : { date: day, calls: 0, games: [] }) };
  if (!env.APISPORTS_KEY) {
    state.error = 'APISPORTS_KEY is not set. Add it as a secret in the Cloudflare dashboard.';
    state.polled = now;
    await env.LIVE.put('state', JSON.stringify(state));
    return state;
  }
  const url = `${API}/games?league=1&season=${season(env, now)}&date=${day}&timezone=America/New_York`;
  try {
    const r = await fetchImpl(url, { headers: { 'x-apisports-key': env.APISPORTS_KEY } });
    state.calls = (state.calls || 0) + 1;
    state.polled = now;
    state.why = why;
    const left = r.headers.get('x-ratelimit-requests-remaining');
    if (left != null) state.quotaLeft = Number(left);
    const json = await r.json().catch(() => null);
    const err = !r.ok ? `API-Sports returned HTTP ${r.status}` : errText(json?.errors);
    state.http = r.status;
    const rl = {};
    for (const [k, v] of r.headers) if (/ratelimit/i.test(k)) rl[k.toLowerCase()] = v;
    state.limits = Object.keys(rl).length ? rl : null;
    if (err) {
      state.error = err;
      state.fails = (state.fails || 0) + 1;
      state.errorsToday = (state.errorsToday || 0) + 1;
      if (state.fails === 1) state.account = await account(env, fetchImpl);
      // API-Sports resets daily quotas at 00:00 UTC.
      if (/day|daily/i.test(err)) state.blocked = Math.ceil((now + 1) / 864e5) * 864e5 + 60e3;
      // "Per minute" refusals come and go (API-Sports seems to count Cloudflare's shared addresses),
      // so retry next minute, five times in a row, then back off: 10, 20, 40 minutes, then hourly
      // (at most 10 minutes while a game is live).
      else if (/limit|quota|requests/i.test(err) || r.status === 429) {
        const n = state.fails - 5, cap = (state.games || []).some(g => LIVE.has(g.st)) ? 10 : 60;
        state.blocked = now + (n <= 0 ? 50e3 : Math.min(cap, 10 * 2 ** (n - 1)) * 60e3);
      }
    } else {
      state.error = null;
      state.blocked = null;
      state.account = null;
      state.fails = 0;
      state.games = simplify(json);
      state.updated = now;
      // For /health: how many games API-Sports sent, and any team names that didn't match.
      const raw = Array.isArray(json?.response) ? json.response : [];
      state.rawGames = raw.length;
      state.unmatched = [...new Set(raw.flatMap(g => [g?.teams?.away?.name, g?.teams?.home?.name]).filter(n => n && !abbr(n)))].slice(0, 10);
    }
  } catch (e) {
    state.error = 'Could not reach API-Sports: ' + String(e && e.message || e).slice(0, 200);
    state.polled = now;
  }
  await env.LIVE.put('state', JSON.stringify(state));
  return state;
}

const cors = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'GET, OPTIONS' };
const json = (body, maxAge = 20) => new Response(JSON.stringify(body), {
  headers: { 'Content-Type': 'application/json', 'Cache-Control': `public, max-age=${maxAge}`, ...cors },
});

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(poll(env, Date.now()));
  },
  async fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (request.method === 'OPTIONS') return new Response(null, { headers: cors });
    const s = JSON.parse((await env.LIVE.get('state')) || 'null') || {};
    if (pathname === '/live') {
      return json({ date: s.date || null, updated: s.updated || null, polled: s.polled || null,
        pollSeconds: Number(env.POLL_SECONDS) || 450, games: s.games || [], error: s.error || null });
    }
    if (pathname === '/health') {
      return json({ ok: !s.error, keySet: !!env.APISPORTS_KEY, date: s.date || null, lastCall: s.polled ? new Date(s.polled).toISOString() : null,
        lastUpdate: s.updated ? new Date(s.updated).toISOString() : null, reason: s.why || null, callsToday: s.calls || 0,
        quotaLeft: s.quotaLeft ?? null, refusedToday: s.errorsToday || 0, gamesToday: (s.games || []).length, apiGames: s.rawGames ?? null, unmatchedTeams: s.unmatched || [], error: s.error || null,
        blockedUntil: s.blocked && s.blocked > Date.now() ? new Date(s.blocked).toISOString() : null,
        httpStatus: s.http ?? null, limits: s.limits || null, account: s.account || null,
        pollSeconds: Number(env.POLL_SECONDS) || 450 }, 0);
    }
    return new Response('Gridiron Lens live scores. Try /live or /health.', { headers: { 'Content-Type': 'text/plain', ...cors } });
  },
};
