# Normalized evidence v1

One JSON object with exactly three fields:
- `schema_version`: integer 1.
- `expected`: nonempty array of objects with exactly `key`, `value`, `absolute_tolerance`, `relative_tolerance`.
- `observed`: array (may be empty) of objects with exactly `key`, `value`.

All keys are exact case-sensitive 1–128 character ASCII labels matching letters, digits, dot, hyphen, underscore, colon or brackets (first character alphanumeric/underscore). Labels not filenames. Unique within each inventory. Values and tolerances are finite JSON numeric tokens, not strings or booleans. Tolerances >=0; absolute tolerance is in measurement units; relative dimensionless. Zero tolerances require exact equality. Negative expected/observed accepted. No implicit units or conversions. Caller establishes expected/observed comparable conditions and thresholds before passing `--comparable`.

Formula: E = abs(observed - expected), L = absolute_tolerance + relative_tolerance * abs(expected). Pass iff E <= L; equality passes. This is an additive absolute+relative tolerance rule, not max(atol,rtol*abs(expected)), percent, symmetric relative error or ULP rule. For zero expected L=atol and no relative error division occurs. Values parsed exactly from decimal tokens into rational arithmetic (not binary float). Output numbers reported as reduced fraction strings (integer if denominator one). No uncertainty inferred. Missing and unexpected keys always prevent aggregate pass, even if all common keys pass.

Limits: 1,000,000 bytes, at most 5,000 expected and 5,000 observed records; number token at most 100 characters, Decimal exponent magnitude at most 300; integer numeric representation bounded by same token rule. Strict schema, duplicate object keys/record keys rejected, nonfinite/invalid data rejected. UTF-8 JSON only, explicit regular file. Output sorted by key, no timestamps. An undeclared comparability result emits no comparisons. Invalid records produce no partial PASS. No physical calibration, statistical test, measurement uncertainty, test generation, source authentication or validation of suitability of tolerances.
