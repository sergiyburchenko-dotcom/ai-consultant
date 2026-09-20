/* AI Consultant service worker (P6-S1).
 * App-shell caching only. NEVER caches: API, WebSocket upgrades,
 * media/avatar streams, TTS/STT audio. Version bump to invalidate.
 */
const CACHE = "ai-consultant-v1";
const SHELL = ["/", "/chat", "/settings", "/manifest.json"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
      )
      .then(() => self.clients.claim())
  );
});

const BYPASS = ["/api/", "/ws", "/mediasoup", "/avatar", "/tts", "/stt", "/vrm-gen"];

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  if (BYPASS.some((p) => url.pathname.startsWith(p))) return; // network only
  if (event.request.method !== "GET") return;

  event.respondWith(
    caches.match(event.request).then(
      (hit) =>
        hit ||
        fetch(event.request).then((res) => {
          const copy = res.clone();
          // Cache static assets (Next chunks, icons); skip HTML navigations
          const ct = res.headers.get("content-type") || "";
          if (res.ok && !ct.includes("text/html")) {
            caches.open(CACHE).then((cache) => cache.put(event.request, copy));
          }
          return res;
        })
    )
  );
});
