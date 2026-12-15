// Gridiron Lens live scores on Vercel: GET /api/live
//
// Calls API-Sports with the APISPORTS_KEY environment variable (Vercel → Project → Settings →
// Environment Variables), never exposed to the browser. Vercel's CDN caches each answer for 30 s,
// so any number of viewers costs about two API calls a minute, and nothing while nobody is watching.
// Parsing is shared with the Cloudflare Worker in live/worker.js.
import { simplify, etDate } from '../live/worker.js';

const API = 'https://v1.american-football.api-sports.io';
const errText = e => !e || (Array.isArray(e) && !e.length) ? null : typeof e === 'string' ? e : Object.values(e).join(' ');

function send(res, status, body, cacheSeconds) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Content-Type', 'application/json');
  res.setHeader('Cache-Control', 'public, max-age=0');
  res.setHeader('CDN-Cache-Control', `public, s-maxage=${cacheSeconds}, stale-while-revalidate=${cacheSeconds}`);
  res.status(status).send(JSON.stringify(body));
}

export default async function handler(req, res) {
  // Query strings would bypass the shared cache and spend requests.
  if (req.url.includes('?')) return send(res, 400, { error: 'No query parameters.' }, 3600);
  const key = process.env.APISPORTS_KEY;
  const now = Date.now();
  // Before 5 a.m. Eastern, keep showing the previous day (late games run past midnight).
  const day = etDate(now - 5 * 3600e3);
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
    return send(res, 200, out, 30);
  } catch (e) {
    return send(res, 200, { ...out, error: 'Could not reach API-Sports: ' + String(e?.message || e).slice(0, 200) }, 15);
  }
}
