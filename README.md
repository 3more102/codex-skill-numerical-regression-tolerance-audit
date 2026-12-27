# Codex Numerical Regression Tolerance Audit

Original offline skill for exact comparison of explicitly supplied keyed numerical scalar measurements and accepted per-key absolute/relative tolerance limits. It detects out-of-limit values and missing or unexpected keys.

## Install and invoke

Copy the entire `.agents/skills/numerical-regression-tolerance-audit/` folder into the target project's `.agents/skills/` directory. In Codex, use `$numerical-regression-tolerance-audit` and supply normalized evidence with already-established units, conditions, references and tolerances. See [OpenAI Agent Skills](https://developers.openai.com/codex/skills).

Direct CLI with Python 3 standard library:

```sh
python3 .agents/skills/numerical-regression-tolerance-audit/scripts/audit.py examples/evidence.json --comparable
python3 -m unittest discover -s tests -v
```

See the bundled [format and limitations](.agents/skills/numerical-regression-tolerance-audit/references/format.md). Exact additive tolerance: abs(observed-expected) <= absolute_tolerance + relative_tolerance*abs(expected). Exit 0 complete pass; 1 numeric failure or incomplete inventory; 2 invalid evidence; 3 comparability not declared. A pass is not a validation of a physical device or scientific uncertainty. All examples are synthetic; no native live Codex invocation or external actions performed.
