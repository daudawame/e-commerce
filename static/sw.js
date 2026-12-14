/* Malandula Enterprise service worker.
   Static assets only. No HTML, account, checkout, admin, stock or price data is cached. */

const CACHE_NAME = 'malandula-static-v1';
const STATIC_ASSETS = [
  '/static/css/style.css',
  '/static/css/responsive.css',
  '/static/css/gallery.css',
  '/static/css/advanced.css',
  '/static/css/shop.css',
  '/static/css/home.css',
  '/static/css/pages.css',
  '/static/js/main.js',
  '/static/js/video-player.js',
  '/static/js/gallery.js',
  '/static/images/logo-mark.svg'
];

const OFFLINE_HTML = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Offline | Malandula Enterprise</title>
<style>body{margin:0;font-family:system-ui,sans-serif;background:#FBF6EC;color:#2C1E16;text-align:center;padding:3rem 1.25rem}
.box{max-width:34rem;margin:auto;background:#fff;border-radius:1rem;padding:2rem;box-shadow:0 10px 30px rgba(22,75,40,.12)}
h1{color:#164B28}button{background:#164B28;color:#fff;border:0;border-radius:.7rem;padding:.9rem 1.2rem;font-size:1rem;margin-top:1rem}</style>
</head><body><div class="box"><h1>You are offline</h1><p>Your connection is unavailable. Reconnect to browse products, check live prices or place an order.</p>
<button onclick="location.reload()">Try again</button></div></body></html>`;

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache =>
      Promise.all(STATIC_ASSETS.map(url => cache.add(url).catch(() => null)))
    ).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => key !== CACHE_NAME).map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  // Navigations always go to the network. A tiny offline page is the only fallback.
  if (request.mode === 'navigate') {
    event.respondWith(fetch(request).catch(() => new Response(OFFLINE_HTML, {
      status: 503,
      headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' }
    })));
    return;
  }

  // Only public static files are cached.
  if (url.pathname.startsWith('/static/')) {
    event.respondWith(
      caches.match(request).then(cached => cached || fetch(request).then(response => {
        if (response && response.status === 200 && response.type === 'basic') {
          const copy = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(request, copy));
        }
        return response;
      }))
    );
    return;
  }

  // Everything else, including checkout/account/admin data, is network only.
  event.respondWith(fetch(request));
});
