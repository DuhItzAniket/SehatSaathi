# Local demo care responses — AI source and meaning review

Reviewed by Codex (AI), 28 October 2026, at the user's request for useful replies after voice recognition. This is not clinician, native-speaker or government approval. It does not activate the older clinical-content packets, symptom triage, a cloud LLM or Hindi speech. It is a separate bounded local-demo capability.

## Source and claim scope

The following official pages were opened and read on 28 October:

| Response | Source and scope checked | Deliberate limits |
| --- | --- | --- |
| Requested adult fever information | [NHS adult fever](https://www.nhs.uk/symptoms/fever-in-adults/): self-care and worsening/non-improving illness sections | Concise paraphrase; no drugs, dose, cause inference or child advice |
| Requested adult cough information | [NHS cough](https://www.nhs.uk/symptoms/cough/): self-care and routine/urgent help sections | Concise paraphrase; no cause, medicine, reassurance that a particular person can wait, or antibiotic recommendation |
| Other health questions | [NHS Conditions A to Z](https://www.nhs.uk/conditions/) | External reference directory, not evidence establishing a person's diagnosis |
| Hospital search | [Google Maps URLs](https://developers.google.com/maps/documentation/urls/get-started): Search API URL syntax and key-free navigation | External listings; no verified facility, distance, beds, specialty, opening hours or live-location claim |

NHS is a UK source. The UI and spoken English limitations state that its service numbers are UK-specific and Indian users need local services. The existing separately sourced India emergency-help control remains available. The reviewed NHS cough page's next review is 8 December 2026; this packet expires earlier, on 27 November. No source review is silently renewed. This is a short attributed summary with links, not a full-page reproduction.

## Routing and translation review

- Only six exact, normalized English/Roman Hinglish requests select adult information: two English and one Hinglish phrase for each topic. Buttons submit these fixed topic requests. Symptom narratives, drug/dose questions, negated or quoted requests, extra child/pregnancy context and prompt-injection suffixes cannot directly select those cards. They receive navigation/fallback, not a clinical interpretation.
- Personal health questions get a concrete path to care, an optional general-information choice and explicit urgency/diagnosis limits. This does not determine whether someone is safe to wait. Asking a user to tell a professional their concern, duration and age is conversation preparation, not a clinical decision.
- Hospital requests show an external Maps link, optional place input and privacy explanation. No raw question, audio, scheme location or device coordinates enter that link. Optional place text is encoded into a fixed HTTPS Google origin only after the user follows the link. Entered place names stay in component memory until clearing/leaving; they are never saved as a language preference.
- English/Roman Hinglish fever and cough summaries preserve adult scope, the worsening-illness conditions and the cough duration. No treatment recommendation, number or certainty is added by translation. Kannada gets reviewed navigation copy and a visible English-source label; it does not receive an unreviewed Kannada self-care card. English playback includes the answer's limitation, rather than omitting it from speech.
- English/Hinglish/Kannada hospital copy preserves the distinction between a search and verified availability. Medical navigation copy preserves the lack of diagnosis/prescription/urgency assessment. Kannada spells out that the two adult-information topics are available only in English and Hinglish. UI link labels, place-field labels and new-tab/privacy notices were compared with these meanings.

`data/demo-care/review.json` binds the complete authored answer packet. Tests must check expiry/drift, ownership and voice confirmation, exact topic routing, unsupported-language fallback and fixed-origin links before handoff. These checks do not measure clinical safety, language comprehension or speech accuracy. Human use and wider medical coverage remain separate work.
