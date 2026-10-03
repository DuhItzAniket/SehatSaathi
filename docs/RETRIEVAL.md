# Evidence retrieval

The retriever admits current records and filters kind, jurisdiction and language before passing candidates to a ranker. A wrong-scope or unreviewed record never reaches the scoring callback. Returned IDs must belong to the filtered candidates. Results include the source record and its content digest.

The first ranker counts lexical overlap, weighting titles twice. It retains negation and numbers but does not understand their clinical meaning. It returns no result for zero overlap. Reciprocal rank fusion combines ordered IDs, ignoring unknown IDs and repeated entries. Its scores are ordering signals, not confidence probabilities or evidence of correctness.

The ranker interface allows a later, measured embedding implementation without changing admission. It accepts at most four rankers and bounds returned candidates. No embedding weights, external model, clinical corpus or retrieval accuracy claim is included. Current English/Roman Hinglish tokenization needs separate evaluation before other scripts are supported.

A retrieved record alone does not authorize a generated answer. Source support, scope, response composition and critical facts require their own checks.
