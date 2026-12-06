// Service Worker — حزمة PWA محلية (مسودة، لم تُنشر ولم تُختبر في متصفح)
// المشروع: space-guard-3d | الكاش مُصدَّر: space-guard-3d-pwa-v2-4ea5d2e8
// الدمج: انسخ ملفات pwa/ إلى جذر المستودع بجوار index.html ثم سجّل sw.js (انظر install.js)
// إصلاح 2026-12-06: توليد أيقونات PNG حقيقية في icons/ (كانت مفقودة ففشل addAll ولم يُثبَّت الـSW) + إضافة icon.svg/install.js للـCORE
const CACHE = 'space-guard-3d-pwa-v2-4ea5d2e8';
const CORE = ["./", "./index.html", "./offline.html", "./manifest.json", "./icon.svg", "./install.js", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/icon-maskable-512.png"];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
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
