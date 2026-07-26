// sw.js - Service Worker for GymTracker PWA
// Handles caching so the app works offline (W3C PWA requirement)

const CACHE_NAME = 'gymtracker-v1';

// Files to cache when the service worker installs
// These are the essential assets the app needs to load
const ASSETS_TO_CACHE = [
    '/',
    '/dashboard',
    '/static/style.css',
    '/static/manifest. json',
    '/offline',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css',
    'https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js',
    'https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js',
];

self.addEventListener('install', event => { 
        console.log('[SW] Installing and caching assets ... ');
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache => {
            return cache.addAll(ASSETS_TO_CACHE);
        })
    );
    // Activate immediately (don't wait for old tabs to close)
    self.skipWaiting();
});

self.addEventListener('activate', event => {
        console.log('[SW] Activating ... ');
    event.waitUntil(
        caches.keys().then(keys => {
            return Promise.all(
                // Delete any cache that isn't the current version
                keys.filter(key => key !== CACHE_NAME)
                    .map(key => caches.delete(key))
            );
        })
    );
    self.clients.claim();
});

// Strategy: try the network; if it fails (offline), serve from cache.
// If neither works, show the offline page.
self.addEventListener('fetch', event => {

    // Only handle GET requests - skip POST/DELETE (form submissions)
    if (event.request.method !== 'GET') return;

    event. respondWith(
        fetch(event.request)
            .then(networkResponse => {
                // We got a network response - cache it for next time
                const responseClone = networkRespomse.clone();
                caches .open(CACHE_NAME) .then(cache => {
                    cache.put(event.request, responseClone);
                });
                return networksRepsonse;
            })
            .catch(() => {
                // Network failed - try the cache
                return caches.match(event.request) . then(cachedResponse => {
                    if (cachedResponse) return cachedResponse;
                    // Nothing in cache either - show offline page
                    return caches.match('/offline');
                });
            })
    );
});
    