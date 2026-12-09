// Service Worker para RadarAlertas PWA
const CACHE_NAME = 'radaralertas-v2.4';
const STATIC_ASSETS = [
  '/',
  '/analizar',
  '/guia',
  '/legal',
  '/manifest.json',
  '/assets/icon-192.png',
  '/assets/icon-512.png',
  '/assets/apple-touch-icon.png',
  '/assets/favicon.png'
];

// Instalación: Precargar recursos esenciales de forma tolerante (nunca bloquear actualización si falla 1 recurso)
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => {
      return Promise.allSettled(STATIC_ASSETS.map(url => cache.add(url)));
    }).then(() => self.skipWaiting())
  );
});

// Activación: Limpiar caches obsoletos
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys => {
      return Promise.all(
        keys.filter(key => key !== CACHE_NAME).map(key => caches.delete(key))
      );
    }).then(() => self.clients.claim())
  );
});

// Intercepción de peticiones
self.addEventListener('fetch', event => {
  const requestUrl = new URL(event.request.url);

  // Ignorar endpoints de API, analítica, datos en vivo, JS o pasarelas externas
  if (requestUrl.pathname.startsWith('/api/') ||
      requestUrl.pathname.startsWith('/_vercel/') ||
      requestUrl.pathname.startsWith('/data/') ||
      requestUrl.pathname.endsWith('.js') ||
      requestUrl.hostname.includes('onrender.com') ||
      requestUrl.hostname.includes('stripe.com') ||
      requestUrl.hostname.includes('telegram.org')) {
    return;
  }

  // Para navegación (páginas HTML): Red primero; nunca sustituir /analizar o /descarga-kit por /index.html
  if (event.request.mode === 'navigate') {
    event.respondWith(
      fetch(event.request)
        .then(response => {
          if (response.status === 200) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then(cache => cache.put(event.request, copy));
          }
          return response;
        })
        .catch(() => {
          return caches.match(event.request).then(cached => {
            if (cached) return cached;
            if (requestUrl.pathname === '/' || requestUrl.pathname === '/index.html') {
              return caches.match('/');
            }
            return new Response('Sin conexión con el servidor. Recarga la página en unos segundos.', {
              status: 503,
              headers: { 'Content-Type': 'text/plain; charset=utf-8' }
            });
          });
        })
    );
    return;
  }

  // Para recursos estáticos (imágenes, iconos, estilos, manifest): Cache primero, luego red
  event.respondWith(
    caches.match(event.request).then(cachedResponse => {
      if (cachedResponse) {
        return cachedResponse;
      }
      return fetch(event.request).then(networkResponse => {
        if (networkResponse && networkResponse.status === 200 && networkResponse.type === 'basic') {
          const responseToCache = networkResponse.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(event.request, responseToCache));
        }
        return networkResponse;
      }).catch(() => {
        // Fallback genérico si offline
        return cachedResponse;
      });
    })
  );
});
