# Scheme expressions

The engine supports `all`, `any`, `not`, `eq`, `in`, `gte` and `lte`. Parse every imported rule through `parse_rule` to enforce a maximum 12 levels, 100 nodes and 32 children per node. No code, formula strings or regular-expression execution is accepted.

Facts preserve types and explicit units. Integer amounts use units such as `INR/year`; an amount in `INR/month` cannot be compared without a separately reviewed conversion. Use integer minor units when precision is needed. Booleans are not integers. Strings are not silently converted to numbers.

Missing, wrong-type and wrong-unit facts return `unknown`, with a deterministic list of fields to clarify. False dominates `all`; true dominates `any`; negation preserves unknown. Empty boolean expressions and mixed-type membership sets are invalid. A decisive result needs no extra personal questions.

These results describe a rule expression, not official eligibility or entitlement. Before a real scheme can use this engine, bind its rule to admitted source/review evidence, jurisdiction, effective dates and language-specific questions. No real criteria are installed yet. Test thresholds are synthetic.
