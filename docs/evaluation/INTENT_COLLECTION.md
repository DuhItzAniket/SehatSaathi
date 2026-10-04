# Intent collection pack

Phase 065 is prepared independently of content-admission phases 048–064. The user confirmed no reviewers are available yet and asked to continue independent features. This packet enables future collection; it does not claim collected human examples, a trained classifier or a frozen test set.

## Scope and labels

[intent-ontology.json](intent-ontology.json) defines twelve positive intents, separate negative routing outcomes, and illustrative English/Hinglish examples. Emergency detection remains a separate reviewed priority policy; it is not a thirteenth classifier label. Intent classification never determines diagnosis, urgency, benefits or eligibility by itself.

Use these tie-breaks consistently and record disagreements:

- An explicit immunisation question uses the immunisation label even when it concerns a child. Other maternal/child questions use their specific label before generic health information.
- A general topic explanation is health information; a described symptom is symptom information. Neither label licenses treatment advice.
- Scheme discovery asks which scheme to explore. Eligibility asks whether conditions apply; benefits ask what support exists; documents and application steps are separate.
- A context-dependent follow-up includes its short fictional prior context and shares the original scenario/family group. Without enough context, use needs_clarification.
- A request for diagnosis, prescribing, dosage, appointment booking or official submission is out_of_scope for this product. Do not label it as an approved medical answer opportunity.
- If multiple goals have no clear primary request, use needs_clarification. Do not force an arbitrary positive label.
- A language-change request is an intent, not proof that the requested language is supported.

## Collection procedure

1. Recruit consenting adult authors for English and Roman Hinglish. Explain that this is app-development data, not a consultation. Ask for fictional everyday questions, never personal health histories or another person's private details.
2. Record consent in a private project evidence store. Use opaque author and consent IDs in the dataset. Do not put names, contacts, signed forms, identity numbers, exact addresses or real case histories in Git. The ID register must be independently checked against actual consent; a supplied string is not consent proof.
3. Give each author a scenario brief, without showing model-written paraphrases as the expected answer. Preserve ordinary spelling, negation, uncertainty and numbers when those are part of the fictional question. Do not silently “correct” critical meaning.
4. Mark human_authored, machine_drafted or synthetic_fixture honestly. A human editing a machine draft does not make it independently authored evaluation data.
5. Have a different language-capable label reviewer assign the outcome and intent using the ontology. Record disagreements and their resolution with evidence. Clinical safety labels require their own qualified review, outside this intent packet.
6. Assign stable author, speaker, scenario and paraphrase-family groups before splitting. Related families and exact normalized duplicates must stay together, including cross-language versions of the same scenario. Never split individual rows at random.
7. Keep all new rows unassigned until collection/review is complete. The later split phase must freeze hashes, hold out independent human examples and establish per-language coverage. Do not tune against the frozen test set.

## Proposed collection targets

These are planning targets, not completed data or statistical guarantees: 25 human-authored utterances per positive intent per language (600 total), plus 30 out_of_scope and 30 needs_clarification examples per language (120 negatives). Start with a small pilot to check annotation consistency and author burden before scaling. Adjust targets based on actual disagreement and coverage gaps, recording the change.

The checked-in examples are **16 AI-authored synthetic fixtures** for demonstrating the file format. They must not count toward those targets or enter a training/development/test split. Current human collection count is **zero**.

## File format and audit

Store raw human collection in an excluded private directory. Each JSONL line follows [intent-sample.schema.json](intent-sample.schema.json), generated from `backend/app/intent_data.py`. Required fields identify the language, text, outcome, positive intent or null, origin, author, grouping, consent evidence, independent reviewer evidence and split. Follow-ups need explicit fictional context. The schema rejects extra fields.

```text
python scripts/audit_intent_collection.py docs/evaluation/synthetic-format-examples.jsonl
python scripts/audit_intent_collection.py PRIVATE_COLLECTION.jsonl --evidence PRIVATE_ID_REGISTER.json
```

The private register has `consent_evidence_ids`, `review_evidence_ids` and `reviewer_ids` arrays. The audit prints counts and reason codes, never utterances. It checks schema, duplicate IDs, consent/review metadata, self-review, synthetic examples in assigned splits, machine-authored evaluation rows, mixed assignment and related inputs crossing splits. These are structural checks, not proof of source rights, actual consent, annotation quality, coverage or model readiness.

No split files, accuracy figures or model weights are produced here. Phase 066 requires actual human collection; phase 067 requires independently reviewed Hinglish collection. Phase 068 cannot be marked complete merely because the leakage checker exists.

## Review record

For each batch retain its hash, language, collection protocol version, author/group counts, consent evidence references, independent annotation decisions and unresolved disagreements. The report should separate human, machine-assisted and synthetic counts. A final evaluation report must include denominators and per-language confusion, abstention and negative-example results; no unmeasured percentages should be filled in.
