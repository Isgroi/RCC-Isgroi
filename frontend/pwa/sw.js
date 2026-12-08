// Service worker do app do motorista. Guarda só a tela (página e ícones) para o app abrir rápido
// e mostrar um aviso quando estiver sem rede. Dados da API nunca ficam guardados no celular.
const VERSAO = "isgroi-v1";
const TELA = ["/", "/manifest.webmanifest", "/app/icone-192.png", "/app/icone-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(VERSAO).then(c => c.addAll(TELA)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k !== VERSAO).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.startsWith("/api/")) return;          // sempre direto no servidor
  // Página: tenta a rede primeiro (versão mais nova); sem rede, usa a guardada.
  if (e.request.mode === "navigate") {
    e.respondWith(fetch(e.request).then(r => {
      const copia = r.clone(); caches.open(VERSAO).then(c => c.put("/", copia)); return r;
    }).catch(() => caches.match("/")));
    return;
  }
  e.respondWith(caches.match(e.request).then(r => r || fetch(e.request)));
});
