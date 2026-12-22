/* Sci per Tutti – service worker: conserva nel browser una copia dei file del sito
   (mappe, dati, immagini) per aprirli all'istante alle visite successive.
   Nessun dato personale: solo i file pubblici del sito. */
const VER = 'spt-2'; // cambiare quando si sostituiscono immagini o rilievi già pubblicati
const MAX = 400; // file al massimo in cache, poi si tolgono i più vecchi

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k !== VER) await caches.delete(k);
  await self.clients.claim();
})()));

async function trim(c) {
  const ks = await c.keys();
  for (let i = 0; i < ks.length - MAX; i++) await c.delete(ks[i]);
}

/* risposta subito dalla cache, aggiornamento in sottofondo per la prossima volta */
async function swr(e) {
  const c = await caches.open(VER);
  const hit = await c.match(e.request);
  const net = fetch(e.request).then(r => {
    if (r && (r.ok || r.type === 'opaque')) c.put(e.request, r.clone()).then(() => trim(c)).catch(() => {});
    return r;
  }).catch(() => hit);
  if (hit) { e.waitUntil(net.catch(() => {})); return hit; }
  return net;
}

/* immagini e rilievi (non cambiano): dalla cache senza riscaricarli */
async function cacheFirst(e) {
  const c = await caches.open(VER);
  const hit = await c.match(e.request);
  if (hit) return hit;
  const r = await fetch(e.request);
  if (r && (r.ok || r.type === 'opaque')) c.put(e.request, r.clone()).then(() => trim(c)).catch(() => {});
  return r;
}

/* pagine: prima la rete (contenuti sempre aggiornati), la cache solo se manca la connessione */
async function netFirst(e) {
  const c = await caches.open(VER);
  try {
    const r = await fetch(e.request);
    if (r && r.ok) c.put(e.request, r.clone()).catch(() => {});
    return r;
  } catch (_) {
    return (await c.match(e.request)) || Response.error();
  }
}

self.addEventListener('fetch', e => {
  const q = e.request;
  if (q.method !== 'GET' || q.headers.has('range')) return;
  const u = new URL(q.url);
  if (/\.(mp4|webm)$/i.test(u.pathname)) return;           // il video lo gestisce il browser
  if (q.mode === 'navigate') { e.respondWith(netFirst(e)); return; }
  const same = u.origin === self.location.origin;
  const data3d = u.hostname === 'stefania9898.github.io';
  const img = /\.(jpe?g|png|webp)$/i.test(u.pathname);
  if ((same || data3d) && img) { e.respondWith(cacheFirst(e)); return; }
  if (same || data3d) e.respondWith(swr(e));
});
