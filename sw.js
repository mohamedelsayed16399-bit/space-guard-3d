// Service Worker — حزمة PWA محلية (مسودة، لم تُنشر ولم تُختبر في متصفح)
// المشروع: space-guard-3d | الكاش مُصدَّر: space-guard-3d-pwa-v3-4ea5d2e8
// الدمج: انسخ ملفات pwa/ إلى جذر المستودع بجوار index.html ثم سجّل sw.js (انظر install.js)
// إصلاح 2026-12-06: توليد أيقونات PNG حقيقية في icons/ (كانت مفقودة ففشل addAll ولم يُثبَّت الـSW) + إضافة icon.svg/install.js للـCORE
const CACHE = 'space-guard-3d-pwa-v7-4ea5d2e8';
const PREFIX = 'space-guard-3d-';
function isOwnCache(k) { return k.startsWith(PREFIX) && k !== CACHE && k !== CDN_CACHE && KEEP.indexOf(k) === -1; }
const CDN_CACHE = 'space-guard-3d-cdn-v1';
const KEEP = [CACHE, CDN_CACHE];
const CDN_PREFIXES = ['https://cdn.jsdelivr.net/npm/three@0.160.0/', 'https://cdn.jsdelivr.net/gh/Papyszoo/CC0-Public-Domain-Models@main/'];
function isCDN(url) { return CDN_PREFIXES.some(function (p) { return url.indexOf(p) === 0; }); }
const CORE = ["./", "./index.html", "./offline.html", "./manifest.json", "./icon.svg", "./install.js", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/icon-maskable-512.png"];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter(isOwnCache).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  if (isCDN(req.url)) {
    e.respondWith(caches.open(CDN_CACHE).then((cache) => cache.match(req).then((hit) => {
      if (hit) return hit;
      return fetch(req).then((res) => {
        if (res && (res.ok || res.type === 'opaque')) cache.put(req, res.clone());
        return res;
      });
    })));
    return;
  }
  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).catch(() => caches.match('./offline.html').then((r) => r || caches.match('./index.html')))
    );
    return;
  }
  e.respondWith(
    caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(req, copy));
      return res;
    }).catch(() => hit))
  );
});


/* update: activate the new SW immediately so fixes reach installed clients */
self.addEventListener("install", function () { self.skipWaiting(); });
