# Steiner SAT spectral certificate experiment

This package contains a specialized UNSAT certificate construction and exact checker. It does not solve arbitrary SAT or P versus NP. Scientific novelty has not been established.

Start with **RESEARCH_NOTE.md** for the full theorem, proof, results, limits, and prior work.

## Requirements

Python 3 and NumPy. No SAT solver or numerical linear algebra is needed for the *verification* beyond NumPy's guarded integer matrix operations. The producer uses NumPy numerical routines only to propose integer Gram witnesses.

## Verify the two exported certificates

Run from this directory:

```bash
python3 check_certificate.py certificates/random_balanced-n127-seed1729.cnf certificates/random_balanced-n127-seed1729.npz
python3 check_certificate.py certificates/random_balanced-n255-seed1729.cnf certificates/random_balanced-n255-seed1729.npz
```

Expected output includes `certificate_valid: true`, `certified_unsat: true`, and minimum violated clause bounds **8** and **319**, respectively. The checker reconstructs all matrices from the CNF, verifies its hash, and recomputes every integer residual. Stored floating-point eigenvalue estimates are not used by the checker.

## Regenerate the examples

```bash
python3 spectral_lab.py --t 7 8 --seed 1729 --mode random_balanced --export-dir regenerated --results regenerated-results.json
```

The CNFs are reproducible under the supplied generator. Numerical libraries can propose slightly different integer Gram witnesses; every accepted witness still has to pass the same exact checker. Replaying the included witnesses avoids this numerical-proposal variability.

## Reproduce the additional cases

```bash
python3 spectral_lab.py --t 7 8 --seed 42 2718 --mode random_balanced --results additional-results-rerun.json
python3 spectral_lab.py --t 7 8 --seed 1729 --mode lexical_balanced balanced_planted all_positive --results controls-rerun.json
python3 triangle_audit.py --probe reference/spectral_probe.py --output triangle-audit-rerun.json
```

The certificate's `minimum_violated_clauses: 0` means **inconclusive**, not SAT. A known satisfying witness is reported separately. A solver resource limit means UNKNOWN.

## Files

- `spectral_common.py`: input construction, matrix definitions, exact residual arithmetic, final integer inequality.
- `spectral_lab.py`: candidate witness producer and experiment runner.
- `check_certificate.py`: integer-only replay of a supplied CNF and certificate.
- `certificates/`: the two complete CNFs and compressed integer Gram witnesses.
- `positive-results.json`, `additional-random-results.json`, `control-results.json`, `small-results.json`: actual experiment records.
- `small-independent-dpll.json`: checks from the earlier independent DPLL implementation, including an explicit inconclusive UNSAT example.
- `audit_spectral.py`, `spectral-audit.json`, `VERIFICATION.md`: independent structural and certificate audit.
- `triangle_audit.py`, `triangle-audit-results.json`, `TRIANGLE_AUDIT.md`: exact quotient-triangle decomposition checks and the independent-sign probability caveat.
- `compact_control/`: established Davis-Putnam elimination control, its results, and its oracle dependency.
- `reference/`: earlier representation-bound proof, original spectral probe used by the triangle audit, and the independent DPLL oracle.
- `manifest.json`: file hashes and software versions for this package.

## Compact elimination control

This is an established algorithm used as a comparison, not a novelty claim. Its supplied results show that the first exponential polynomial expansion can be replaced by a small CNF, while later elimination still reaches resource caps on the larger inputs.

```bash
python3 compact_control/prototype.py --oracle reference/sat_lab.py --output compact-control-rerun.json
```

No result in this package has been submitted or published. The exact specialized construction needs further prior-art comparison and external review before being described as an original research contribution.
