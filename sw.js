// Kairos のサービスワーカー：通知と、電波がないときのための保存（ネット優先、つながらない・遅いときは保存分）
const CACHE = "kx-offline-v1";
// 電波がなくても全部の画面が開けるよう、最初にまとめて保存するファイル（中身は暗号化済み）
const PRE = [
  "./",
  "kx.js",
  "push-config.js",
  "push.js",
  "manifest.webmanifest",
  "k.json",
  "img/apple-touch-icon.png",
  "img/icon-192.png",
  "img/icon-512.png",
  "img/splash-bg-dark.jpg",
  "img/splash-bg-light.jpg",
  "img/splash-logo-dark.jpg",
  "img/splash-logo-light.jpg",
  "data/items.enc",
  "data/branches.enc",
  "data/journals.enc",
  "data/manuals.enc",
  "data/watch.enc",
  "data/tools.enc",
  "data/meta.enc",
  "data/review.enc",
  "data/codes.enc",
  "data/cddr-ja.json.enc",
  "data/cddr-sec.json.enc",
  "data/dx-extra.json.enc",
];
const WAIT_MS = 4000; // 電波が弱いとき、この時間を過ぎたら保存分を先に出す

const keyOf = (u) => {
  const url = new URL(u, self.registration.scope);
  return url.origin + url.pathname;
};
async function precache() {
  const c = await caches.open(CACHE);
  await Promise.allSettled(
    PRE.map(async (p) => {
      const res = await fetch(new URL(p, self.registration.scope).href, { cache: "no-cache" });
      if (res.ok) await c.put(keyOf(new URL(p, self.registration.scope).href), res);
    }),
  );
}
self.addEventListener("install", (e) => {
  self.skipWaiting();
  e.waitUntil(precache().catch(() => {}));
});
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("message", (e) => {
  if (e.data === "precache") e.waitUntil(precache().catch(() => {}));
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  const key = url.origin + url.pathname;
  e.respondWith(
    (async () => {
      const c = await caches.open(CACHE);
      const fromCache = async () => {
        let hit = await c.match(key);
        if (!hit && req.mode === "navigate") {
          hit = (await c.match(self.registration.scope + "index.html")) || (await c.match(self.registration.scope));
        }
        return hit;
      };
      const net = fetch(req).then((res) => {
        if (res.ok && res.type === "basic") {
          const copy = res.clone();
          c.put(key, copy).catch(() => {});
        }
        return res;
      });
      const cached = await fromCache();
      if (!cached) return net.catch(() => Response.error());
      // ネット優先。ただし電波が弱く時間がかかるときは保存分を返す（裏で最新を取りに行く）
      return Promise.race([
        net.catch(() => cached),
        new Promise((r) => setTimeout(() => r(cached), WAIT_MS)),
      ]);
    })(),
  );
});

self.addEventListener("push", (e) => {
  let d = {};
  try {
    d = e.data ? e.data.json() : {};
  } catch (_) {
    d = { body: e.data ? e.data.text() : "" };
  }
  e.waitUntil(
    self.registration.showNotification(d.title || "Kairos", {
      body: d.body || "新しい情報が追加されました",
      icon: "img/icon-192.png",
      badge: "img/icon-192.png",
      tag: "kairos-update",
      data: { url: self.registration.scope },
    }),
  );
});

self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = self.registration.scope;
  e.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((list) => {
      for (const c of list) {
        if (c.url.indexOf(url) === 0 && "focus" in c) return c.focus();
      }
      return self.clients.openWindow(url);
    }),
  );
});
