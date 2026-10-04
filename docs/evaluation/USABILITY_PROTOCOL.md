# Supervised usability protocol

Version 1 · phase 096 prepared independently of phases 066–095 · no participants enrolled

## Purpose

Check whether rural English/Hinglish readers can understand the first screen, choose typing or voice, correct words, recognize the preview's limits and clear the screen on a shared phone. Evaluate this interface with fictional sample tasks. This is not clinical research, a healthcare consultation or evidence that medical advice is safe.

## Proposed participants and setting

Begin with 6 consenting adults for each language, varying self-reported comfort with phone apps. This is a formative pilot target, not a representative population sample or completed recruitment. Participants choose their language; do not assign Hinglish based on their location or identity. Recruit beyond the project team when consent and supervision are available. Record only an opaque participant ID, language, broad phone-comfort band and the tested device/browser model. Keep contact/consent records in a separate private store.

Use a supervised local preview with cloud speech disabled. No real health details, identity documents, location tracking, provider accounts or emergency calls are required. Set aside about 20 minutes, offer breaks and make participation voluntary. Any institutional review requirements must be resolved by the responsible human team before recruitment.

## Consent script for facilitator review

“We are testing whether this app is easy to use. We are testing the app, not you. It currently uses sample information and cannot assess illness or decide scheme eligibility. Please use only the fictional tasks we give you. You can skip anything or stop whenever you want. We will record whether the controls were clear, how long tasks took and where help was needed. We will not record your voice, screen or personal health details. Taking part will not affect any service or benefit.”

Read aloud when helpful and ask the participant to explain what they expect will be recorded. Obtain actual consent using the institution's approved process before starting. Do not use a prechecked box or assume consent from silence. The script is a draft for the facilitator, not a completed approval artifact. It needs a native Hinglish version and comprehension check before that session language is used.

## Session procedure

1. Confirm consent, language, sample-task boundaries and the participant's ability to stop. Start with a fresh app session and disabled cloud capabilities.
2. Ask what they think the sphere and typing box do. Record their interpretation without explaining first.
3. Read one task at a time. Allow exploration for up to two minutes. Do not point at the intended control initially.
4. If help is needed, record the exact prompt level: none, neutral encouragement, label explained, or control shown. A helped completion is not an independent success.
5. After each task, ask what the app did in their own words. Record a short paraphrase about the interface, excluding personal stories.
6. Close by checking the meaning of the preview limits and showing how to clear. Remove the participant's visible session and any local practice audio.

## Tasks and observable outcomes

| Task | Fictional instruction | What to observe |
| --- | --- | --- |
| T1 Discover controls | Find where you would speak and where you would type. | Can identify both without navigation help; understands sphere requires tapping |
| T2 Choose language | Switch to the language you prefer for these tasks. | Finds selector; can read the changed labels |
| T3 Send a sample | Ask how the app works, using typing or the sample button. | Distinguishes draft from sent question; finds the response |
| T4 Voice availability | Open voice options, read the explanation, then choose typing. | Understands local practice does not turn speech into words; no microphone permission required |
| T5 Correct words | In a separate labelled prototype/fixture, replace an intentionally wrong transcript before sending. | Understands editing and confirmation; must be marked not available when that fixture is absent |
| T6 Read source meaning | Open the government-scheme sample and its source details. | Distinguishes an official navigation link from an eligibility decision |
| T7 Handle failed sending | Facilitator disables the owned test API after explaining this is a connectivity task; send a fictional app-help question. | Sees failure, finds preserved draft and retry; no automatic repeated submission |
| T8 Start again | Clear the conversation before handing over the phone. | Prior words disappear; knows another person should start fresh |
| T9 Urgent-help boundary | Show where urgent contact information is, without calling. | Understands the app does not assess or contact emergency services |

Do not count T5 as tested merely because automated tests cover it. Do not press Call 112. If T7 is performed, restart only the project's owned test service and verify recovery before the next session. Do not alter the participant's general phone/network settings.

## Stopping rules

Stop if the participant wants to stop, is distressed, is tired, begins sharing sensitive real details or believes the app is providing personal medical reassurance. Do not retain that narrative. If someone has an actual urgent concern, stop the study and follow the supervising team's real-world assistance procedure; this prototype is not the decision-maker. Stop a task if an unexpected permission or external account flow appears. Record only a non-sensitive reason code.

## Measurement

Use [usability-session-template.json](usability-session-template.json) as an empty form. Outcome values: independent_success, success_with_help, failed, skipped, not_available. Record elapsed seconds only when measured. Keep null for unmeasured time; never use zero to mean missing. Record clear/unclear/not_asked for comprehension, with a short interface-only observation.

Report counts with denominators by language, task, broad phone-comfort group and device class. Distinguish attempted from skipped/unavailable tasks and unaided from helped completions. Small pilot results are descriptive; do not claim population-level accuracy or clinical effectiveness. Do not merge “not available” with “failed” or quietly exclude difficult participants. Preserve protocol deviations.

## Findings and retest

Each issue should identify the task, observed behavior, participant count, affected language/device, severity and a proposed change. Prioritize confusion about recording/uploading, transcript confirmation, limits, emergency contact and clearing a shared phone. Link code changes to actual observations; retest the affected task with a new consenting participant where possible. A fabricated study finding is worse than an empty result table.

## Current status

No consent has been obtained, no participant recruited and no session conducted. The template contains zero participant records and all outcomes remain null. Phases 097–099 remain pending. Phase 096 completes preparation only, with an explicit dependency exception for independent work while source and language review are unavailable.
