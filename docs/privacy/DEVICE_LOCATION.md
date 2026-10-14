# Optional device location — phase 127

14 October 2026. Implementation and AI source/wording review by Codex. The existing manual area selector remains available without permission or a location fix.

## Product flow

Open the optional area panel → read the location explanation → press Use my location → browser permission if needed → approximate Karnataka suggestion → confirm Use this area or choose manually. The panel explains the present Karnataka-only lookup scope. A confirmed area affects language-button suggestions for this visit. It never changes the active/saved language, fills a scheme fact or assigns a person's residence. A Karnataka match does not infer Bengaluru.

Permission denial, unsupported browser/insecure context, unavailable location, timeout, offline state, insufficient accuracy, boundary proximity and unsupported areas offer manual selection. Existing chosen areas remain intact on failure. Choosing a radio option, Skip, Cancel or closing the panel invalidates a pending suggestion. Hidden-page/departure handling, conversation clearing and unmount also discard pending or unconfirmed results. Late callbacks cannot revive them. Manual selection still works offline.

## Geocoding choice

Use a local point-in-polygon lookup against one pinned state outline. The app loads a separate static lookup chunk only after the person presses Use my location, before requesting coordinates. It sends no coordinates to the app server or an external reverse-geocoding service, and needs no provider account or key. [Dataset provenance and attribution](../../data/regions/README.md) records the exact source, extraction, licences, dates and limits.

The browser may use its own location service; the app's disclosure says so. The app cannot control that service's processing or storage. The [W3C Geolocation specification](https://www.w3.org/TR/2026/CR-geolocation-20260326/) describes browser permission, one-shot requests and recipient privacy expectations. The app requests a fresh fix with high accuracy off, maximum age zero and a ten-second acquisition timeout. Its own fifteen-second deadline also bounds module-loading and permission waiting, which the browser's acquisition timeout need not include. Cancelling ignores later callbacks; `getCurrentPosition` has no abort operation, so this does not promise to dismiss a browser prompt or stop its underlying service.

The app reads latitude, longitude, reported accuracy and timestamp only inside the callback. It checks finite/ranged values, rejects accuracy above 10 km and fixes more than thirty seconds from the app clock, then returns only a supported region ID or a failure category. No position object, exact location or browser error message is placed in React state, the DOM, URLs, requests, storage, logs or analytics. The callback retains no coordinate reference after processing. This is ordinary memory disposal, not guaranteed forensic erasure.

## Boundary and confirmation limits

The matcher handles the outer polygon and holes. A local equirectangular segment-distance calculation rejects points within the reported accuracy plus **5 km** of any polygon edge, including holes. A strict interior match yields only `IN-KA`. The margin is an engineering choice, not a proven geographic accuracy bound; simplification, old source data and inaccurate device reports remain possible. Confirmation and manual correction are required. No continuous watch, IP lookup, city guess, demographic ranking or official boundary claim is made.

The one-origin packaged app changes its Permissions-Policy from denying geolocation to `geolocation=(self)`. Camera remains denied, microphone remains self-only, third-party framing remains denied, and `connect-src 'self'` remains intact. Browser permission is still required. The same-origin permission change enables the explicit feature; it does not grant location permission automatically.

## Interface and maintainability

`requestDeviceRegion` owns the bounded request and cancellation closure; `regionLookup` owns the static geometry and pure matcher. `useDeviceRegion` retains only status/area and handles lifecycle cleanup. `RegionPicker` owns confirmation/manual controls; App's existing clear action cancels pending location. The source boundary checker still prohibits private browser persistence; the language-only exception from phase 126 remains unchanged.

Seventeen new labels were compared in English, Hinglish and Kannada. [The Kannada review addendum](../evaluation/KANNADA_LANGUAGE_REVIEW.md) records the meanings and updated resource bindings. This is AI review only. No native-user comprehension, physical-device location accuracy, clinical or government approval is claimed.

## Verification and rollback

The full `scripts/verify.py` run passed 506 backend tests and 153 frontend tests, source/resource/admission checks, OpenAPI generation, TypeScript and the production build. The static geometry is a separate 190.67 kB chunk (82.08 kB gzip), loaded only on the location action. `scripts/prepare_region_boundary.py work/location-source.geojson` reproduced the checked packet from the downloaded source. `scripts/smoke_server.py --url http://127.0.0.1:8787` passed against the actual packaged app, including the same-origin location header.

In-app browser checks used an ignored QA page mounting the real App with synthetic browser fixes; no actual device permission or location was used. At 360px, confirmation preserved English, a typed draft and the in-progress Uttar Pradesh scheme answer; Enter confirmed and returned focus to the area summary. Denial preserved the chosen area. Offline manual selection worked. A cancelled delayed fix could not replace Bengaluru. At 320px, Kannada confirmation/rejection and Hinglish controls enlarged to 32px were usable without horizontal overflow (305px document/client width after the scrollbar). Rejection returned focus to manual choices. Inspected the ordinary preview controls separately; test page closed and viewport reset. Local screenshots: `work/phase-127-hinglish-enlarged.png` and `work/phase-127-device-location.png`. React changes were reviewed against the React best-practices checklist for effects, cleanup, deferred loading and semantic controls. The phase record records the final commit checkpoint. Synthetic tests cover real bundled geometry at fixed public test points, polygon holes/edges, poor/stale fixes, denied permission, deadlines, module/browser failure, cancelled/late results, hidden/departed pages, offline fallback, explicit confirmation and separation from conversation/language/scheme state. These are engineering fixtures, never captured user locations or field-study results.

Revert the phase commit to remove the controls, lookup chunk, data and permission-header change. There is no location database, saved coordinate or migration to undo. Existing optional language memory is independent. Future area expansion requires source and geometry review, attribution, uncertainty cases and an authored product profile; it cannot expand scheme jurisdiction.
