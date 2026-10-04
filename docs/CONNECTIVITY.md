# Connectivity and cache boundaries

The browser's connectivity events provide an offline hint; an online hint does not prove the server or provider is reachable. Offline mode leaves the typed draft editable in memory, disables Send and cloud voice, and cancels active work. Reconnecting never submits a question automatically. Request failures also preserve the draft for an explicit retry.

The preview registers no service worker and writes no conversations to localStorage, sessionStorage, IndexedDB or CacheStorage. API requests use `cache: no-store`; the server sends no-store responses. Private content is never placed in a URL. Static artwork and compiled assets contain no user content and may later be cached separately by the production server.

Reloading offline may therefore fail to load the app, and an unsent draft will be lost on reload or privacy expiry. This is an explicit limit, not an offline medical-answer claim. An installable offline shell can be added later only with a public-asset allowlist and tests that exclude every API response and recording.
