# First build evidence

4 October 2026 · engineering preview · English/Hinglish

The assistant opens directly on a listening sphere with typing and language selection nearby. The interface includes the requested Indian block-print artwork. Local text conversations, official navigation links, recording controls, editable transcript handling and bounded session behavior are implemented. Live cloud speech, reviewed health guidance and eligibility screening are not yet enabled.

## What can be demonstrated now

| Journey | Actual behavior | Evidence |
| --- | --- | --- |
| Open on a phone-sized screen | Sphere, speak label, language selector and typing are visible | [Browser report](qa/REPORT.md), [phone screenshot](qa/phone-home.jpg) |
| Type in English or Hinglish | Local app-help and explicit limited-coverage responses | Live API/browser checks; integrated UI tests |
| Ask about schemes | Official myScheme navigation with source details | [Source disclosure screenshot](qa/phone-sources.jpg) |
| Tap the sphere | Explains local practice when the cloud service is unavailable | Browser disclosure check; synthetic recorder tests |
| Receive a transcript | Edit and explicitly send; old uploads cannot repopulate a cleared conversation | Mocked transcription route and full-app tests |
| Clear or leave | Cancels local work and expires ephemeral state | UI, ownership, expiry and isolation tests |
| Lose connectivity | Typing remains available; draft stays in memory; no automatic resend | Frontend connectivity tests |
| Need urgent help | User-selected official 112 contact information | Verified MHA source; browser check without placing a call |
| Run the packaged preview | One origin, restricted static routes and read-only container runtime | Production browser check and hosted container smoke test |

The sphere's listening level is driven by the recorder's real measured audio state when recording is active. No microphone permission was granted in the browser review, so actual human recording quality and hardware behavior are not claimed here. Synthetic recorder tests establish control flow only.

## Verification actually completed

Code under test: phase 041 commit `eea52b3cbcca353d5dea689ad990a7547ead3815`. The phase 042 commit adds this report and its evidence index.

- Local full verification: **95 backend tests**, **26 frontend tests across 13 files**, TypeScript, generated API contract checks, source boundary checks and production build all passed.
- One known non-failing warning remains: the installed Starlette test client deprecates its httpx integration. It is not hidden.
- Actual FFmpeg/ffprobe validation tests use generated synthetic audio. Provider calls are mocked.
- Fresh-source dependency installation was independently checked in phase 039 on Windows/Python 3.12/Node 25, using the exact Python and npm locks.
- [Hosted phase 039 run](https://github.com/DuhItzAniket/SehatSaathi/actions/runs/37170656756): succeeded on Ubuntu/Python 3.12/Node 24.
- [Hosted phase 040 run](https://github.com/DuhItzAniket/SehatSaathi/actions/runs/37184980141): succeeded, including Docker build and a smoke check in the read-only container.
- Local packaged server passed its HTTP smoke script and completed a synthetic text conversation in Chromium with no console warning/error. [Saved rendered evidence](qa/packaged-conversation.jpg).
- Operator preflight found the audio decoder available, no enabled transcription provider, and **zero admitted content records**. No external provider request was sent.

At this build the production JavaScript is 262.19 kB (82.70 kB gzip) and CSS is 12.42 kB (3.53 kB gzip), excluding artwork. These are build sizes, not measured download or interaction latency on rural networks.

## Implementation that is not active content

Admission checks, three-valued scheme rules, beneficiary isolation, safety-policy ordering, scoped retrieval, provider privacy routing and persistent usage reservations have synthetic regression coverage. Their presence does not establish a reviewed medical corpus or measured clinical accuracy. The active `/api/turns` route uses the local preview composer. No trained intent model, embedding index or general-purpose generator is claimed.

English and Hinglish UI packs are development drafts. Hinglish is a product locale with separate speech-language handling. The registry and shared message keys support future language packs, but no Kannada pack or Kannada speech accuracy is declared available.

## Remaining evidence and release work

| Missing evidence | Consequence |
| --- | --- |
| Exact permitted documents and current source comparison | Real health/scheme records remain unadmitted |
| Independent scheme and qualified clinical review | Screening and automatic urgency rules remain disabled |
| Native English/Hinglish audience review | Copy is a development draft |
| Actual provider account, retention and cost review | Cloud audio remains disabled |
| Live synthetic endpoint trial and consented language samples | No ASR accuracy, language quality or latency figures |
| Low-end phones, screen readers, 200% zoom and noisy environments | Viewport checks do not establish target-device acceptance |
| Consented rural usability study | No task-completion or comprehension rate |
| Selected private host and rollback rehearsal | No hosted release or public pilot |

No accounts were created, payments enabled, official applications submitted or emergency calls placed. The current app is suitable for engineering demonstrations with sample questions. It is not ready to support real health decisions.

## SDLC record and next checkpoint

[FIRST_BUILD_COMMITS.json](FIRST_BUILD_COMMITS.json) records exact commit hashes and plain-language subjects through phase 041. Each completed phase includes a requirement, changes, actual verification, limits and rollback notes in [phases/](phases/). Each checkpoint command pushed and compared the remote main hash with local HEAD. Git history remains the authority for subsequent work.

Next: phase 043 creates the acquisition inventory from the supplied plan. Then inspect exact reuse policies and acquire source documents. Human-dependent checkpoints stay pending until real evidence exists; independent engineering can continue with an explicit dependency note.
