/* App files are refreshed with every release; 3D data is kept until the data itself changes. */
const APP = 'atlas-app-da1ed44a07', DATA = 'atlas-data-f7f89ae7f3', SHELL = ["./","app.js?v=da1ed44a07","style.css?v=da1ed44a07","data/atlas.json?v=da1ed44a07","fonts/geist-latin-wght-normal.woff2","fonts/geist-latin-ext-wght-normal.woff2","icon.svg","icon-192.png","manifest.json"];
self.addEventListener('install', e => e.waitUntil(caches.open(APP).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x.startsWith('atlas-') && x !== APP && x !== DATA).map(x => caches.delete(x)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (/\/data\/(full|lite)\//.test(u.pathname)) { e.respondWith(caches.open(DATA).then(async c => { const h = await c.match(e.request); if (h) return h; const r = await fetch(e.request); if (r.ok) { const k = r.clone(); e.waitUntil(c.put(e.request, k).catch(() => {})); } return r; })); return; }
  if (e.request.mode === 'navigate') { e.respondWith(fetch(e.request).then(r => { if (r.ok) { const k = r.clone(); e.waitUntil(caches.open(APP).then(c => c.put('./', k))); } return r; }).catch(() => caches.match('./'))); return; }
  e.respondWith(caches.match(e.request).then(h => h || fetch(e.request)));
});
