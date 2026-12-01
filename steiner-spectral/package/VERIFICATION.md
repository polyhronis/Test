# Verification record

The supplied candidate passed independently written algebraic checks and exact replay of both exported certificates. This is internal computational and mathematical review, not external peer review or a machine-checked proof in a formal proof assistant.

## Main certificate audit

The complete receipt is `spectral-audit.json`; the independent audit implementation is `audit_spectral.py`.

- Full coefficient dictionaries of the clause-count identity matched for n=7,15,31.
- Full coefficient dictionaries of the quartic redistribution identity matched for n=7,15,31, with 7,105,1,085 quartic supports respectively.
- All **384** exported Gram matrices were replayed using guarded integer arithmetic: 128 for the 127-variable instance and 256 for the 255-variable instance.
- Independently written Python unbounded-integer calculations recomputed **122,304** residual entries, comprising three complete rows of every matrix.
- Exact rational threshold calculations confirmed the bounds **8** and **319**. They also checked that the next integer was not certified by the same inequality.
- A certificate with an altered residual and a certificate with an altered Gram entry were both rejected.
- The mathematical signs, factors, strict inequalities, and denominator clearing in RESEARCH_NOTE.md equations (5)-(9) were reviewed and matched the implementation and exported certificate values.

The receipt records SHA-256 hashes for the core sources, auditor, both input CNFs, both exported witnesses, and the reviewed manuscript sections.

To replay this audit from the package directory:

```bash
python3 audit_spectral.py
```

## Quotient-triangle audit

The complete receipt is `triangle-audit-results.json` and the derivation is `TRIANGLE_AUDIT.md`.

- All 16 possible local four-clause product sign patterns were checked.
- 464 whole K_v blocks were reconstructed independently for n=7,15,31,63, two seeds, and both independent-product and balanced-literal models.
- All 2,187 balanced Fano signings were enumerated to check the difference between the two probability models.

The deterministic decomposition passed in both models. The usual independent-summand matrix-Bernstein argument applies to the independent model; it is not asserted for the balanced model used by the exported examples.

## Established compact-elimination control

The control's records are in `compact_control/results.json`.

- 232 first-variable checks confirmed the compact CNF bucket sizes.
- 256 two-variable formula sets and both orders gave 2,048 exact pointwise projection checks.
- All eight n=7/n=15 runs completed with satisfying witnesses checked against their original inputs.
- All eight n=31/n=63 runs reached a work or clause limit and returned UNKNOWN.

These capped runs establish observed limits of that implementation. They are not mathematical lower bounds on every compact-elimination algorithm.
