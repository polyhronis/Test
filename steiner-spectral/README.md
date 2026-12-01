# Exact spectral certificates for signed Steiner-triple 3-SAT

Draft paper (not submitted, not peer reviewed): `paper/steiner-spectral.pdf`.

- `package/` — the original research package: instance generator, certificate producer,
  integer checker, the two exported certificates (n=127, n=255), audits and notes.
- `experiments/independent_check.py` — certificate checker sharing no code with the package.
- `experiments/aow_equivalence.py` — checks that K_s is the symmetrized crossed (AOW) flattening block.
- `experiments/solver_baseline.py` → `solver_baseline.json` — CaDiCaL 1.5.3 on all instance families.
- `experiments/drat_size.py`, `experiments/rup_check.py` — size and independent RUP check of CaDiCaL's refutations.

Key results: both spectral certificates verify (every assignment violates ≥ 8 and ≥ 319
clauses). But CaDiCaL refutes every random-balanced instance in ≤ 0.04 s with ~1 KB
verified proofs, and the lexical-balanced instances are satisfiable. These formulas are
not hard; nothing here bears on P vs NP.

Requirements: Python 3, NumPy, `python-sat` (for the solver experiments only).

```bash
python3 experiments/independent_check.py package/certificates/random_balanced-n255-seed1729.{cnf,npz}
python3 experiments/solver_baseline.py 900
python3 experiments/rup_check.py
python3 experiments/aow_equivalence.py
```
