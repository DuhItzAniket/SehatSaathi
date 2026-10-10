# Emergency contact navigation — phase 060

AI self-review by Codex, 10 October 2026. This is a review of explicit contact navigation, not clinical approval or a participant study.

## What is admitted

The first runtime ruleset recognizes 22 whole-message requests: 12 English and 10 Roman Hinglish aliases in `data/rules/emergency-navigation-v1.json`. Examples are “emergency number”, “call an ambulance” and “ambulance chahiye”. Matching ignores case, repeated whitespace and surrounding spaces, periods, exclamation marks and question marks. It does not interpret clauses or symptoms.

The answer gives conditional India-specific 112 guidance, says the app cannot assess the emergency or place a call, and offers the existing contact dialog. A separate tap opens that dialog; the caller must choose its telephone link. Location is not inferred. Outside India, the answer directs the person to the local emergency number without guessing one.

## Source and wording review

Read the [Ministry of Home Affairs ERSS page](https://www.mha.gov.in/en/commoncontent/emergency-response-support-system-erss) on 10 October 2026. It describes 112 as the nationwide single emergency number and routing to health, police, fire and other dispatchers. The displayed page update date is 13 September 2024; the access date is not a new policy date. Existing `emergency_india` source metadata now records the actual access date.

The app uses this factual contact number and original short navigation wording. It imports no clinical PDF passages and asserts no license for those PDFs. The clinical knowledge manifest remains empty. The broader source packet's rights, currentness and interpretation questions remain unresolved.

I reviewed both answer strings against that limited fact. English and Hinglish both retain India, 112, inability to call or assess, a manual control and the outside-India condition. English playback must equal the reviewed English display string. Hinglish playback stays disabled. This does not measure rural comprehension, native-speaker acceptance or pronunciation.

## Admission and withdrawal

`emergency-navigation-review-v1.json` binds the complete alias rule, emergency source record and both display answers with a canonical SHA-256 digest. It identifies the reviewer as Codex, the method as AI navigation review and clinical approval as false. Missing, malformed, changed, future-dated or expired evidence disables this route and removes `explicit_emergency_navigation` from capabilities. An altered English speech string also disables admission.

The review window ends on 8 January 2027. This is a project maintenance interval of 90 days, not an official expiry of 112. Review validity uses the Indian calendar date. The always-visible manual emergency control remains available when this narrow automatic navigation route is disabled.

Deploy code, locale files, source metadata, rule and review as one version; restart the API after any content update. Some answer/source objects are loaded at startup. Do not edit content or re-sign review records in a running deployment.

## Verification performed

- Full local verification: 198 backend tests and 33 frontend tests passed, plus source validators, 28 annotated policy cases, OpenAPI/type generation, TypeScript checks and production build.
- New raw-text cases cover supported requests and rejection of negation, hypothetical/past statements, quotation, symptom-only text and extra instructions. All 22 configured aliases are exercised. Mutation cases check rule/source/display/speech changes, false clinical approval, missing review, expiry and future dates.
- Real local API browser checks at a 360 × 800 viewport: English “emergency number” and Hinglish “ambulance chahiye” returned the expected answer and manual button. Both dialogs exposed `tel:112` only after a click. No telephone link was activated and no microphone access was requested. Hinglish playback was disabled as expected. Document width was 345 pixels inside the 360-pixel viewport, with no horizontal overflow.
- The initial browser check exposed an old API process. It was restarted and the current-code journeys were repeated successfully. [Phone screenshot](../../qa/060-emergency-navigation-phone.png).

## Remaining work

Phase 060 is scoped to explicit emergency contact navigation. Automatic symptom assessment from the original clinical admission scope remains unfinished: the phase 059 harness consumes manual annotations, not natural-language inputs. Do not use its 28 passing cases as evidence of clinical detection. Longer requests and spelling variants outside the finite aliases may fall through to limited-coverage replies; the manual emergency control stays visible. No diagnosis, treatment, emergency severity judgment, ambulance dispatch or outcome guarantee is provided.
