# Public generation validation

Phase 081 implements an **offline reference validation stage** independently of the pending provider/account phases. No external generator, HTTP generation endpoint or UI answer path is enabled. The production knowledge manifest has no admitted generation corpus. All current validation fixtures are synthetic and use `example.org` source metadata.

## Reference contract

`ProviderPolicy.prepare_public` accepts only a configured canonical public topic and admitted records. Its immutable output now retains jurisdiction and exact record digests in addition to public excerpts. No parameter accepts a personal question, transcript, session or beneficiary facts. Duplicate source IDs and mismatched topic catalogue keys are rejected.

Future model output is bounded JSON containing `topic_id`, `response_language` and up to six `claims`. Each claim has plain `text` and one to five canonical `source_ids`. The model cannot provide URLs, titles, publisher names, metadata or additional fields. Parsing rejects duplicate JSON keys, malformed JSON, nesting failures, invalid types and oversized output; errors expose fixed reason codes without copying provider text.

`validate_references` checks each citation against the prepared topic, not every source in the corpus. Before resolving metadata it re-runs admission and checks language, jurisdiction, source body and exact record digest. A changed, withdrawn, conflicted or expired record fails the whole draft. Every accepted reference is rebuilt from trusted server metadata, including its original source URL, section, date and record digest. Repeated citations across claims are allowed; duplicate IDs inside a claim are rejected.

Plain claim text cannot contain URL-like tokens, markup or hidden control characters. Unicode compatibility normalization is used for this rejection check, while accepted text is preserved. This deliberately conservative check can reject compact abbreviations resembling domains. It is not a general detector for every human-readable obfuscation or a semantic security guarantee. A discovered Devanagari-domain gap was fixed and retained as a regression case.

The return type is an immutable `ReferenceCheckedDraft`, **not** `AnswerEnvelope`. It has no `display_text`, speech output or UI conversion. Reference identity alone does not prove that a statement follows from a cited source. Do not connect this stage directly to display or speech. Phase 082 now supplies the independent critical-text wrapper described below; evidence meaning evaluation, provider preflight and complete service integration remain separate requirements.

## Critical text contract (phase 082)

`backend/app/critical_generation.py` implements `validate_critical_draft`. For a critical public topic, the caller supplies a server-controlled `CriticalTextContract` and a registry mapping contract IDs to trusted exact digests. The contract binds the topic, response language, review/expiry dates, complete prepared-context digest, and an ordered list of required claim texts and source IDs. The prepared digest includes the canonical question, jurisdiction, evidence bodies, source digests and evidence order. No contract or approval field is accepted in model output. Missing, changed, untrusted, future or expired contracts fail closed.

The wrapper revalidates the contract and runs the existing reference validator against current source admission. It then requires **exact equality of the entire claim sequence, wording and per-claim citation order**. Numbers, written-out numbers, decimal/scientific notation, dates, scheme names, units, negation, qualifications and Unicode variants cannot be changed while preserving a valid result. Claims cannot be omitted, added, duplicated or reordered to move a qualification away from its statement. Even whitespace/paraphrase changes are rejected. This deliberately restricts critical passages to reviewed wording; it is not a numeric regex pretending to understand unrestricted prose.

The immutable `CriticalCheckedDraft` contains resolved server source metadata and the exact contract version. It has no display/speech conversion. Model output still cannot reach the UI through this module. The contract registry must be loaded from controlled review artifacts, never derived from the model output, session or request. All critical-topic drafts must go through this wrapper; a missing contract must not trigger a reference-only fallback. Directly serving the same reviewed local text remains an option and would avoid an unnecessary model request.

No production critical contract or trusted registry has been populated, and no provider adapter has been connected. The current tests use synthetic text about fictitious tokens and a fictitious scheme. A registry entry means the caller trusts that exact artifact; this code cannot certify who reviewed it or that its statements are correct. An explicit negative-boundary test shows that an unsupported statement would pass if it were incorrectly placed in a trusted contract. Source entailment, completeness of the original contract and clinical/content approval remain separate work.

### Maintaining a critical contract

Review the complete statement sequence in each supported language against its exact source records; preserve numbers, dates, named schemes, units and qualifications. Record the review and its expiry, then register the artifact digest independently of provider output. Changing any wording, source context or date requires a new binding and deliberate review. Withdraw a registry entry to disable the contract. Current source admission can also withdraw it even while its own review window is valid. Future adapter/UI tests must prove rejection uses a local continuation without displaying or speaking raw output.

## Future integration order

1. Obtain actual account/model/terms approval and a reviewed public-topic corpus.
2. Prepare a canonical topic through the existing provider policy; preserve that exact context across the request.
3. Obtain bounded provider output without sending personal chat data.
4. Run reference validation against current admission state. Run the critical-fact and meaning checks before composing any answer.
5. Construct source links from resolved server metadata. On rejection, use the existing local continuation; never display or speak the raw draft or switch providers silently.

Reference validation does not authorize a provider call, select a model, prove a licence or replace content review. The actual provider pipeline and UI rejection integration must be exercised when phases 079–080 become possible. Keeping phase 081 complete records the implemented independent validation module; it does not complete those dependencies.

## Tests and maintenance

Synthetic tests cover English/Hinglish, multiple claims, citations outside the prepared topic, unknown and duplicate IDs, links/markup, Unicode, hidden controls, extra metadata, duplicate JSON keys, output limits, context mismatch, record changes and withdrawal/expiry. A deliberately unsupported synthetic assertion with a valid citation is accepted by this stage to document its semantic limit.

Run `python -m pytest backend/tests/test_generation_validation.py backend/tests/test_critical_generation.py backend/tests/test_provider_policy.py` and `python scripts/verify.py`. Critical-text tests additionally cover changed values, spelling/script variants, dates, units, scheme names, qualifiers, statement order, trusted-version and context mismatch, expired/withdrawn sources, citation reassignment and immutable results. No network or paid provider is used by the validation tests. Changes to the model-output schema must preserve sanitized failures and require updated tests and service integration checks before activation.
