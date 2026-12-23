// Service worker: guarda o app no aparelho para abrir mesmo sem internet.
// Ao mudar qualquer arquivo do app, aumente a versão abaixo.
const CACHE = "biblia-v14";
const FILES = ["./", "./index.html", "./manifest.webmanifest", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/apple-touch-icon.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)));
  // A versão nova espera o botão "Atualizar" do app (mensagem "atualizar").
});

self.addEventListener("message", e => { if (e.data === "atualizar") self.skipWaiting(); });

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE && k !== "biblia-config").map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  // Áudios: sempre direto da internet (o robô troca os arquivos todo dia).
  if (new URL(req.url).pathname.includes("/audio/")) return;
  // Página: tenta a internet primeiro (para pegar a versão nova) e usa a cópia guardada se estiver sem sinal.
  if (req.mode === "navigate") {
    e.respondWith(fetch(req).then(r => { const copy = r.clone(); caches.open(CACHE).then(c => c.put("./index.html", copy)); return r; })
      .catch(() => caches.match("./index.html")));
    return;
  }
  // Demais arquivos (ícones, fontes): usa a cópia guardada e busca na internet só se não tiver.
  e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => {
    if (r.ok || r.type === "opaque") { const copy = r.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
    return r;
  })));
});

// Lembrete com o app fechado (só no Android, com o app instalado, quando o sistema deixa rodar).
const ymd = d => d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
async function lembrete() {
  const c = await caches.open("biblia-config");
  const r = await c.match("./config.json");
  if (!r) return;
  const cfg = await r.json();
  const now = new Date();
  if (!cfg.on || cfg.doneDay === ymd(now)) return;
  const at = n => new Date(now.getFullYear(), now.getMonth(), now.getDate(), Math.floor(n / 60), n % 60).getTime();
  const due = (cfg.slots || []).map(at).filter(x => x <= now.getTime()).pop();
  if (!due || (cfg.sent || 0) >= due) return;
  const d = Math.min(364, Math.max(0, Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()) - new Date(2027, 0, 1)) / 864e5)));
  await self.registration.showNotification("Hora da leitura da Bíblia", { body: "Leitura de hoje: " + (cfg.refs ? cfg.refs[d] : ""), icon: "icons/icon-192.png", badge: "icons/icon-192.png", tag: "leitura", renotify: true, lang: "pt-BR" });
  cfg.sent = Date.now();
  await c.put("./config.json", new Response(JSON.stringify(cfg), { headers: { "Content-Type": "application/json" } }));
}
self.addEventListener("periodicsync", e => { if (e.tag === "lembrete") e.waitUntil(lembrete()); });

self.addEventListener("notificationclick", e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(list => {
    for (const w of list) if ("focus" in w) return w.focus();
    return self.clients.openWindow("./");
  }));
});
