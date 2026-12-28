/* Service Worker, aus VAMIREO.recruiting übernommen.
 *
 * Gespeichert werden ausschließlich Programmdateien (Name mit Prüfsumme) und die Offline-Seite, nie Antworten
 * der API. Seiten kommen immer zuerst vom Server, deshalb mischen sich keine Versionen.
 */
const CACHE = "vamireo-linkprotect-v1";
const OFFLINE = "/app/offline.html";
const PRECACHE = [OFFLINE, "/app/offline.css", "/app/icons/icon-192.png", "/app/icons/favicon-32.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE)
      .then((c) => c.addAll(PRECACHE))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== self.location.origin || url.pathname.startsWith("/api/")) return;
  if (req.mode === "navigate") {
    event.respondWith(fetch(req).catch(() => caches.match(OFFLINE)));
    return;
  }
  if (!url.pathname.startsWith("/assets/") && !url.pathname.startsWith("/app/icons/")) return;
  event.respondWith(
    caches.match(req).then(
      (hit) =>
        hit ||
        fetch(req).then((res) => {
          if (res.ok) {
            const copy = res.clone();
            void caches.open(CACHE).then((c) => c.put(req, copy));
          }
          return res;
        }),
    ),
  );
});
