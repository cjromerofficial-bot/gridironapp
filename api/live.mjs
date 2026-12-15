// Gridiron Lens live scores on Vercel: GET /api/live
//
// GET /api/live?date=YYYY-MM-DD (optional; Eastern date, today or the two days before).
// Calls API-Sports with the APISPORTS_KEY environment variable (Vercel → Project → Settings →
// Environment Variables), never exposed to the browser. Vercel's CDN caches each answer for 30 s,
// so any number of viewers costs about two API calls a minute, and nothing while nobody is watching.
// Parsing is shared with the Cloudflare Worker in live/worker.js.
import { simplify, etDate } from '../live/worker.js';

const API = 'https://v1.american-football.api-sports.io';
const FINAL = new Set(['FT', 'AOT', 'CANC', 'PST']);
const errText = e => !e || (Array.isArray(e) && !e.length) ? null : typeof e === 'string' ? e : Object.values(e).join(' ');

function send(res, status, body, cacheSeconds) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Content-Type', 'application/json');
  res.setHeader('Cache-Control', 'public, max-age=0');
  res.setHeader('CDN-Cache-Control', `public, s-maxage=${cacheSeconds}, stale-while-revalidate=${cacheSeconds}`);
  res.status(status).send(JSON.stringify(body));
}

export default async function handler(req, res) {
  const key = process.env.APISPORTS_KEY;
  const now = Date.now();
  // Before 5 a.m. Eastern, "today" is still the previous day (late games run past midnight).
  const today = etDate(now - 5 * 3600e3);
  // Only ?date=YYYY-MM-DD for today or the two days before, so the shared cache can't be bypassed
  // (finished games stay on the app until the next nflverse refresh).
  const recent = [0, 1, 2].map(d => etDate(now - 5 * 3600e3 - d * 864e5));
  const q = new URL(req.url, 'http://x').searchParams;
  const extra = [...q.keys()].filter(k => k !== 'date');
  const day = q.get('date') || today;
  if (extra.length || !recent.includes(day)) return send(res, 400, { error: 'Only ?date= for today or the two days before.', allowed: recent }, 300);
  const season = Number(process.env.SEASON) || (new Date(now).getUTCMonth() >= 8 ? new Date(now).getUTCFullYear() : new Date(now).getUTCFullYear() - 1);
  const out = { date: day, updated: null, source: 'vercel', games: [], error: null };
  if (!key) return send(res, 200, { ...out, error: 'APISPORTS_KEY is not set in Vercel.' }, 60);
  try {
    const r = await fetch(`${API}/games?league=1&season=${season}&date=${day}&timezone=America/New_York`,
      { headers: { 'x-apisports-key': key } });
    const json = await r.json().catch(() => null);
    const err = !r.ok ? `API-Sports returned HTTP ${r.status}` : errText(json?.errors);
    out.quotaLeft = Number(r.headers.get('x-ratelimit-requests-remaining')) || null;
    if (err) return send(res, 200, { ...out, error: err }, 15);
    out.games = simplify(json);
    out.updated = now;
    out.apiGames = Array.isArray(json?.response) ? json.response.length : 0;
    // A day whose games are all over (or a past day) changes rarely: cache it for 10 minutes.
    const settled = day !== today || (out.games.length > 0 && out.games.every(g => FINAL.has(g.st)));
    return send(res, 200, out, settled ? 600 : 30);
  } catch (e) {
    return send(res, 200, { ...out, error: 'Could not reach API-Sports: ' + String(e?.message || e).slice(0, 200) }, 15);
  }
}
