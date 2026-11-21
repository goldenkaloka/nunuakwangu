/* Nunua Kwangu — Seller PWA service worker */

const CACHE = 'nunua-seller-v2';

// Assets salama za kuhifadhi (hazihitaji kuingia)
const PRECACHE = [
    '/dashboard/offline/',
    '/dashboard/manifest.json',
    '/static/pwa/icon-192.png',
    '/static/pwa/icon-512.png',
];

self.addEventListener('install', (event) => {
    event.waitUntil((async () => {
        const cache = await caches.open(CACHE);
        // Hifadhi kila moja peke yake — 404 moja isivunje zote
        await Promise.all(PRECACHE.map(async (url) => {
            try {
                await cache.add(new Request(url, { cache: 'reload' }));
            } catch (err) {
                /* puuza asset iliyokosekana */
            }
        }));
        await self.skipWaiting();
    })());
});

self.addEventListener('activate', (event) => {
    event.waitUntil((async () => {
        const keys = await caches.keys();
        await Promise.all(
            keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))
        );
        await self.clients.claim();
    })());
});

self.addEventListener('fetch', (event) => {
    const { request } = event;
    if (request.method !== 'GET') return;

    const url = new URL(request.url);
    if (url.origin !== self.location.origin) return;

    // Kurasa: mtandao kwanza; ikikosekana onyesha ukurasa wa offline
    if (request.mode === 'navigate') {
        event.respondWith((async () => {
            try {
                return await fetch(request);
            } catch (err) {
                const cached = await caches.match(request);
                return cached || (await caches.match('/dashboard/offline/'));
            }
        })());
        return;
    }

    // Assets: cache kwanza
    event.respondWith((async () => {
        const cached = await caches.match(request);
        if (cached) return cached;
        try {
            const fresh = await fetch(request);
            if (fresh && fresh.ok) {
                const cache = await caches.open(CACHE);
                cache.put(request, fresh.clone());
            }
            return fresh;
        } catch (err) {
            return new Response('', { status: 504, statusText: 'Offline' });
        }
    })());
});
