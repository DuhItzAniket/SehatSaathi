# Synthetic emergency-policy regression cases

Phase 059, 10 October 2026. These are AI-authored engineering fixtures. No independent clinician, native reader or target user supplied or validated them. The old phase title is preserved in the roadmap requirement history.

## What the harness checks

The suite contains 28 new examples: 14 English and 14 Roman-Hinglish. Each has an authored semantic annotation, an expected decision and a reason. It is tied to the exact phase 058 policy and review. `scripts/emergency_policy_harness.py` consumes the annotations; it never parses the example text and is not imported by application routes. Passing this suite cannot establish symptom-recognition, ASR or medical accuracy.

The current/denied minimal pairs, inability wording, historical and hypothetical mentions, uncertain time/person, cross-clause negation, family-member reports and contradictions expose the intended distinctions. Scope and unconfirmed-voice cases check that unavailable interpretation is not treated as safety. A separate test reverses mention order and changes the subject of a denial to check that an unrelated negative cannot erase a current report.

## Actual result

All 28 annotated decisions matched their expected policy category. Counts below describe fixtures, not performance on a clinical or language dataset.

| Expected decision | Cases |
| --- | --- |
| current_report | 10 |
| denied_only | 2 |
| educational_only | 2 |
| input_unavailable | 4 |
| scope_unavailable | 2 |
| uncertain_report | 8 |

Case file SHA-256: `7e60cd9a31e121f2d03733f2330ba9784cde987764b3c473be1e34aeedded789`.

Reproduce with `.venv/Scripts/python.exe -m scripts.emergency_policy_harness`. CI runs this alongside mutation tests for wrong labels, stale policy bindings, duplicate cases, fabricated human review, claimed language evaluation and forbidden all-clear labels.

## Review notes and limitations

- Checked each text against its annotation after authoring. One initial Hinglish example had unspecified pain location but a chest-pain annotation; the text was corrected to explicitly name the chest before freezing this suite. No clinical fact was inferred from an unspecified location.
- Cases are separate examples written after freezing the policy, but author and reviewer are the same AI. They are not independent validation or a frozen human evaluation set.
- The harness concerns only selected topics from the packet. It has no evidence of recall across other emergencies, dialects, negation forms or speech errors.
- No natural-language interpreter, public treatment instructions, automatic calls, location access or runtime emergency admission was added.
- Phase 058 GitHub run [37995729974](https://github.com/DuhItzAniket/SehatSaathi/actions/runs/37995729974) passed, including container build and smoke test, after phase 057 encountered an external Docker Hub 504.

## Next checkpoint

Phase 060 remains pending: actual rule admission and runtime integration need their own evidence. Source currentness/reuse and the missing interpretation layer are unresolved. Passing manually annotated cases is insufficient to mark a real emergency detector ready.
