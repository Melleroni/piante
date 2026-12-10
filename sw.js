// Cache offline della web app "Flashcard piante".
// Pagina: prima dalla rete (così arrivano gli aggiornamenti), se offline dalla cache.
// Foto e icone: prima dalla cache (non cambiano).
const VERSIONE = 'piante-v26';
const BASE = ['./', 'index.html', 'manifest.webmanifest', 'foto.txt',
  'icone/apple-touch-icon.png', 'icone/icon-192.png', 'icone/icon-512.png', 'icone/icon-maskable-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSIONE).then(c => c.addAll(BASE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('piante-') && k !== VERSIONE && k !== 'piante-foto').map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  if (url.pathname.includes('/img/')) {
    e.respondWith(caches.open('piante-foto').then(c => c.match(e.request).then(r => r ||
      fetch(e.request).then(res => { if (res.ok) c.put(e.request, res.clone()); return res; }))));
    return;
  }
  if (url.pathname.endsWith('versione.txt')) return; // sempre dalla rete: serve a scoprire le nuove versioni
  if (e.request.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('index.html')) {
    e.respondWith(fetch(e.request.url, { cache: 'no-cache', credentials: 'same-origin' }).then(res => {
      if (res.ok) { const copia = res.clone(); caches.open(VERSIONE).then(c => c.put('index.html', copia)); }
      return res;
    }).catch(() => caches.match('index.html')));
    return;
  }
  e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(r => r || fetch(e.request)));
});
