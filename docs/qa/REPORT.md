# Browser review — 4 October 2026

Tested the rendered app in the Codex Chromium browser against the live localhost Vite and FastAPI services. No cloud service, human microphone recording, emergency call or real health narrative was used.

## Checks performed

| Check | Result |
| --- | --- |
| 360 × 800 English home | No horizontal overflow; typing begins at about 643 px; visible buttons/selects are at least 48 px high |
| 320 × 640 narrow screen | Document width 305 px inside a 320 px viewport, with scrollbar space; no horizontal overflow |
| 640 × 360 landscape | No horizontal overflow; emergency dialog stays 328 px high and scrolls internally |
| 1366 × 900 desktop | No horizontal overflow; bounded central assistant layout and visible typing control |
| Scheme sample → Send | Live API response appears with an official-navigation source, publisher and checked date |
| Source disclosure | Opens myScheme details without implying an eligibility decision |
| Clear conversation | Prior question/answer disappear |
| Hinglish switch and help question | UI and actual answer use the selected pack; unavailable Hinglish playback is stated |
| Voice choices without provider | Local practice disclosure appears before microphone access |
| Emergency help | 112 and the MHA link are visible; no call activated |
| Keyboard dialog | Enter opens; Escape closes and returns focus |
| Skip to typing | Enter moves focus to the question field |

The browser log retained one historical Vite reload error from the earlier source-encoding issue. There were no new error entries during this review after reload; the encoding issue was repaired and the production build passed in phase 032. One scroll-to-top automation command timed out during viewport restoration; a fresh state check confirmed the dialog was closed, and the home link restored the starting view. This was not counted as an app test failure or silently ignored.

## Saved rendered evidence

- [Phone home](phone-home.jpg)
- [Phone source details](phone-sources.jpg)
- [Phone Hinglish conversation](phone-hinglish.jpg)
- [Phone emergency help](phone-emergency.jpg)
- [Desktop home](desktop-home.jpg)

Viewport overrides were removed after testing. The app tab remains open on the English home screen.

## Not measured

Actual low-end Android/iPhone behavior, browser microphone permissions/hardware, noisy/dialect speech quality, local-voice intelligibility, 200% browser zoom, screen-reader comprehension, slow-network timing and rural-user usability remain separate acceptance work. Passing these viewport checks does not establish those outcomes.
