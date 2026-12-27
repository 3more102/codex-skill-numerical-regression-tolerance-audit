---
name: numerical-regression-tolerance-audit
description: Audit explicit keyed expected and observed numeric scalar records against declared per-key absolute and relative tolerances, using exact arithmetic and reporting missing or extra measurements. Use for deterministic regression verdicts, not convergence or benchmark statistics.
---

# Numerical regression tolerance audit

1. Obtain the authoritative expected values, candidate observations and already-declared per-key absolute and relative tolerances. Confirm keys represent the same quantity, unit, scale, reference conditions, and intended baseline. Do not invent or adjust thresholds after seeing candidate results, infer missing observations, or silently change units.
2. Normalize the supplied records according to [the format](references/format.md). Use only finite JSON numbers, unique exact keys, and the full expected and observed inventories. Numeric strings, NaN and Infinity are not accepted.
3. Run `python3 <skill-directory>/scripts/audit.py evidence.json --comparable` only if baseline and candidate are comparable and thresholds are explicitly accepted. If not, omit the flag: no regression conclusions will be drawn.
4. Interpret exact `|observed - expected| <= atol + rtol * |expected|`. Negative expected values use their absolute magnitude; zero expected values rely entirely on absolute tolerance. The inequality includes its boundary. No binary floating-point introduces rounding. The supplied thresholds are treated as definitions rather than evidence of scientific validity.
5. Report every failure, missing key and unexpected key, with exact error/allowed limit. Exit 0 means complete comparable inventory within thresholds; 1 means failed or incomplete evidence; 2 malformed; 3 comparability not declared. Do not call a passing numeric comparison physical validation, statistical confidence, convergence, or performance improvement.

The helper reads only the explicit file; it never runs measurements, retries, changes golden values or publishes evidence. Keep sensitive input keys and measurements in the working environment.
