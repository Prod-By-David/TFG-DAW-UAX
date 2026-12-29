// Service worker de SafeTrip: permite abrir la aplicación aunque falle la conexión.
//
// Estrategia "primero la red": siempre intenta traer la última versión y,
// si no hay conexión, usa la copia guardada.
// Las peticiones a /api NUNCA se guardan: son datos privados del usuario.

const CACHE = 'safetrip-v1'

self.addEventListener('install', (evento) => {
  evento.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(['/', '/manifest.webmanifest'])))
  self.skipWaiting()
})

self.addEventListener('activate', (evento) => {
  // Borra las cachés de versiones anteriores
  evento.waitUntil(
    caches
      .keys()
      .then((claves) => Promise.all(claves.filter((c) => c !== CACHE).map((c) => caches.delete(c))))
  )
  self.clients.claim()
})

self.addEventListener('fetch', (evento) => {
  const peticion = evento.request
  const url = new URL(peticion.url)

  if (peticion.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api')) {
    return // se deja pasar a la red sin tocarla
  }

  evento.respondWith(
    fetch(peticion)
      .then((respuesta) => {
        if (respuesta.ok) {
          const copia = respuesta.clone()
          caches.open(CACHE).then((cache) => cache.put(peticion, copia))
        }
        return respuesta
      })
      .catch(async () => {
        const guardada = await caches.match(peticion)
        if (guardada) return guardada
        // Sin conexión y navegando a una pantalla: se entrega la página principal
        return peticion.mode === 'navigate' ? caches.match('/') : Response.error()
      })
  )
})
