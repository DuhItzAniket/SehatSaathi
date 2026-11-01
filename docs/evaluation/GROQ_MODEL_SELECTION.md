# Groq candidate selection for public demo topics

Phase 079 · 1 November 2026. Selected **openai/gpt-oss-120b** as the next adapter candidate for bounded public-topic experiments. This is not application activation, clinical approval or a general quality benchmark. Existing local answers remain the demo response path.

## Contract and account evidence

The actual account model listing and earlier fixed-word tests succeeded. The user confirmed the Free plan with no paid billing. On 1 November, the official [model catalogue](https://console.groq.com/docs/models) lists GPT-OSS 20B and 120B as production models; [structured-output documentation](https://console.groq.com/docs/structured-outputs) supports strict JSON schemas for both. The selected endpoint is the official `POST https://api.groq.com/openai/v1/chat/completions`, bearer authentication, no streaming or tools, low reasoning effort and a bounded completion size.

Orbit discovery/integration was also consulted. Its selected resource was `urn:orbit:endpoint:v1:aNKmUZkYKg0x0ThT29ok9nmdJfEqI8Yh:groq:chat-completions`. The returned brief omitted structured-output fields and gave `/v1/chat/completions` without the official `/openai` prefix. The authoritative Groq documentation and successful direct requests resolved those gaps; the incomplete brief was not used as the final contract. No key was sent to Orbit.

The ordinary public-topic tests do not establish permission to upload personal audio or narratives. Groq's account-specific data-control setting/audio quota remains unresolved under phases 071-072. The earlier cloud transcription exact-match failure is retained in RELEASE_COVERAGE.md. This selection proceeds independently of microphone/listener phases 074-078 because only fixed public guide text is sent.

## Actual comparison

`scripts/compare_groq_public.py --run` made six requests: the same three English public-topic excerpts for each model. An ignored SQLite ledger capped this experiment at six requests; each request capped completion at 512 tokens. No retry, model fallback, billing change, recording or personal question occurred. Credentials were read locally from the ignored file and never printed. Results and the AI comparison are retained in [the public experiment report](groq-public-model-comparison.json).

| Model | Voice help | Hospital navigation | Demo limits | Structured contract |
| --- | --- | --- | --- | --- |
| GPT-OSS 20B | 0.703 s | 0.553 s | 0.549 s | 3 of 3 passed JSON/topic/language/reference checks |
| GPT-OSS 120B | 0.802 s | 0.882 s | 0.759 s | 3 of 3 passed JSON/topic/language/reference checks |

Every request returned HTTP 200. These are one observation per case, not latency percentiles. Valid JSON and a known source ID did not establish faithful content.

## Meaning review and decision

The 20B hospital answer invented an in-app search by name/location and described Maps as an additional separate feature. The supplied excerpt only described an external Maps search and optional town/village. The 20B limits answer also blurred a potential match to criteria into a match with a government facility and omitted the Uttar Pradesh scope. Its voice answer returned four claims despite a two-to-three-claim instruction.

The 120B hospital answer kept the external-search distinction, optional place, availability/suitability limits and confirmation step. Its other answers still omitted details: voice help omitted agreement/permission, and the limits answer omitted urgency and the detailed scheme scope. Those omissions matter if the outputs are used as complete workflow or critical-rule explanations. They are not approved replacements for the current reviewed text.

Select 120B for the next bounded adapter because it preserved the hospital-navigation source in this small comparison. Do not infer that it is medically reliable or always better. Every rendered critical statement still needs the exact reviewed-text contract; noncritical drafts need meaning checks and an honest fallback. Do not connect either model directly to `/api/turns` or expose raw provider drafts to the browser.

Next phase 080 implements the bounded public-topic adapter and validation integration. Runtime activation requires an admitted public corpus/contract and a complete tested response path. The Word presentation guide remains accurate: live cloud answers are not enabled.
