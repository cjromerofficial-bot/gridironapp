// Gridiron Lens service worker: the app opens offline with the last data it loaded,
// but pages, data.json and wp.json always come from the network first when you're online.
const VERSION = 'gl-v13';
const SHELL = ['/', '/index.html', '/manifest.webmanifest', '/icons/icon-192.png', '/icons/icon-512.png', '/icons/apple-touch-icon.png', '/icons/favicon-32.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

// Navigation requests can't be re-fetched with extra options, so fetch them as-is;
// everything else bypasses the HTTP cache to get the latest deploy.
const networkFirst = async (req, key) => {
  const c = await caches.open(VERSION);
  try {
    const r = req.mode === 'navigate' ? await fetch(req) : await fetch(req.url, { cache: 'no-store' });
    if (r.ok) c.put(key, r.clone());
    return r;
  } catch (err) {
    const hit = await c.match(key, { ignoreSearch: true });
    if (hit) return hit;
    throw err;
  }
};
const staleWhileRevalidate = async req => {
  const c = await caches.open(VERSION);
  const hit = await c.match(req);
  const net = fetch(req).then(r => { if (r.ok || r.type === 'opaque') c.put(req, r.clone()); return r; }).catch(() => hit);
  return hit || net;
};

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin === location.origin) {
    if (url.pathname.startsWith('/api/')) return;  // live scores: always straight from the network
    if (req.mode === 'navigate') e.respondWith(networkFirst(req, '/'));
    else if (url.pathname === '/data.json' || url.pathname === '/wp.json' || url.pathname === '/index.html') e.respondWith(networkFirst(req, url.pathname));
    else e.respondWith(staleWhileRevalidate(req));
  } else if (/fonts\.(googleapis|gstatic)\.com$/.test(url.hostname)) {
    e.respondWith(staleWhileRevalidate(req));
  }
});
