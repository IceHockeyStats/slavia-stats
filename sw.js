/* Service worker – offline provoz. Aplikace: nejdřív síť (aby se načetla nová verze), bez sítě z mezipaměti. */
const CACHE = 'slavia-stats-v3';
const CORE = ['./', './index.html', './manifest.webmanifest', './icons/icon-192.png', './icons/icon-512.png', './icons/apple-touch-icon.png'];
const FB = 'https://www.gstatic.com/firebasejs/10.12.2/';
const FBF = ['firebase-app-compat.js', 'firebase-auth-compat.js', 'firebase-firestore-compat.js'].map(f => FB + f);

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE).then(() =>
    Promise.all(FBF.map(u => fetch(u, { mode: 'cors' }).then(r => r.ok && c.put(u, r)).catch(() => {}))))));
  self.skipWaiting();
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (u.pathname.endsWith('/rozpis.json')) return; // rozpis si aplikace drží sama
  if (u.origin === location.origin) {
    // aplikace: síť → uložit do mezipaměti; offline → mezipaměť
    const nav = r.mode === 'navigate' || /\/(index\.html)?$/.test(u.pathname);
    e.respondWith(fetch(nav ? new Request(r.url, { cache: 'no-store', credentials: 'same-origin' }) : r).then(res => {
      if (res.ok) { const cp = res.clone(); caches.open(CACHE).then(c => c.put(r.mode === 'navigate' ? './index.html' : r, cp)); }
      return res;
    }).catch(() => caches.match(r.mode === 'navigate' ? './index.html' : r, { ignoreSearch: true }).then(m => m || caches.match('./index.html'))));
    return;
  }
  if (u.href.startsWith(FB)) {
    e.respondWith(caches.match(r).then(m => m || fetch(r).then(res => { if (res.ok) { const cp = res.clone(); caches.open(CACHE).then(c => c.put(r, cp)); } return res; })));
  }
});
