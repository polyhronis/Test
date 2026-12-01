# A Spectral Obstruction in Random Projective-Steiner 3-SAT (draft)

- `obstruction.tex` / `obstruction.pdf`: the paper. Main result: Theorem 4.1. For any fixed alpha0 > 0
  and epsilon in (0, 1/12), throughout alpha0*n^(3/2) <= m <= (1/12 - epsilon)*n^(3/2)*(log n/log log n)^(1/4),
  with high probability over a random fixed-m support the criterion fails for every literal signing.
  Sufficient condition: Theorem 5.1 and Corollary 5.2 (random signs).
- `check_obstruction.py` → `check_obstruction.json`: exact checks of the quotient partition, the
  piece decomposition, local probabilities (with signs and support-only, all sign patterns),
  subspace/coset facts, the star eigenvalue, and the binomial mode bound (Lemma 3.3).
- `finite_sample.py` → `finite_sample.json`, `finite-sample-table.tex`: illustrative data (Table 1).

Reproduce (Python 3, NumPy):

    python3 check_obstruction.py
    python3 finite_sample.py      # about 10 minutes; uses ../sparse/sparse_common.py

Novelty is provisional; not submitted; not peer reviewed.
