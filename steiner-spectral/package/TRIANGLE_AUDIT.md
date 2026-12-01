# Quotient-triangle decomposition audit

The proposed deterministic decomposition is correct. Its independent-summand probability model must be distinguished from the balanced-literal generator in `spectral_probe.py`.

## Exact local identity

Fix a nonzero vector `v` in F2^t. The matching pairs `{a,a+v}` are the nonzero points of the quotient by `<v>`. There are `d=(n−1)/2` such points.

Take a quotient triple, choose representatives `a,b`, and put `c=a+b`. It lifts to four original triples:

1. `(a,b,c)`
2. `(a,b+v,c+v)`
3. `(a+v,b,c+v)`
4. `(a+v,b+v,c)`

Let their clause-sign products be `t0,t1,t2,t3`. The three corresponding block entries are

```
K_ab = (t0*t3 + t1*t2)/2
K_ac = (t0*t2 + t1*t3)/2
K_bc = (t0*t1 + t2*t3)/2.
```

If the four-product is −1, all three entries vanish. If it is +1, all three entries are ±1 and their product is +1. Thus the active matrix is diagonally switching-equivalent to the ordinary triangle adjacency matrix, with eigenvalues `2,−1,−1`. In particular its operator norm is 2, and on its three coordinates `X²=X+2I`.

Every pair of quotient points lies in exactly one quotient triple. Every original triple not containing `v` belongs to exactly one four-triple lift. Consequently `K_v` is the sum of these edge-disjoint triangle matrices. There are `d(d−1)/6` summands, and each quotient point lies in `(d−1)/2` summands.

## Independent clause-product model

Assume the original clause products are mutually independent, uniform ±1 variables. The four-product for a lift is uniform ±1, so a summand is active with probability 1/2. Different quotient triples use disjoint original clauses and hence give independent summands for a fixed `v`.

The exact 16-pattern enumeration gives `E[X]=0`, `E[X²]=I` on the three coordinates. The variance statistic for `K_v` is therefore `(d−1)/2`, and each summand has maximum eigenvalue at most 2.

Tropp's self-adjoint matrix Bernstein inequality (Theorem 6.1(ii)) gives, for `s≥0`,

```
Pr(lambda_max(K_v) >= s) <= d * exp(-s² / (d−1 + 4s/3)).
```

A union bound over the `n` pivots replaces the prefactor by `nd`. Independence between different `K_v` blocks is unnecessary for that union bound. For failure probability `delta`, put `L=log(nd/delta)`; a sufficient threshold is

```
s = (2/3)*L + sqrt((4/9)*L² + (d−1)*L).
```

Primary source for the concentration theorem: Joel A. Tropp, *User-friendly tail bounds for sums of random matrices*, Foundations of Computational Mathematics 12 (2012), 389–434, Theorem 6.1. Author preprint: https://tropp.caltech.edu/papers/Tro11-User-Friendly-preprint.pdf ; arXiv: https://arxiv.org/abs/1004.4389 . The triangle decomposition and the substitution of its parameters above are independently derived here; no novelty is asserted.

## Balanced literals are a different model

The current generator chooses exactly `(d−1)/2` positive occurrences of each variable. Occurrences of the same variable are dependent, so original clause products and quotient-triangle matrices need not be independent. Even zero mean fails exactly.

For that balanced model, one occurrence has mean `−1/d`, while two distinct occurrences of the same variable have product mean `−1/d`. A lift has six variables, each occurring twice in the four-product. Hence

```
E[t0*t1*t2*t3] = d^(-6)
Pr(active) = (1+d^(-6))/2
E[K_ab] = -d^(-5).
```

These are exact moments, not asymptotic approximations. Also the product of all original clause products is fixed by the total number of negative literal occurrences. For `t≥3` it equals +1 deterministically.

The audit exhaustively checks all `3^7=2,187` balanced signings of the Fano instance (`d=3`). It finds active probability `365/729`, mean block off-diagonal `−1/243`, and four-product mean `1/729`. Therefore the zero-mean iid Bernstein derivation cannot be applied unchanged to the balanced generator. Small means do not repair the missing independence hypothesis.

## Finite exact validation

`triangle_audit.py` enumerates all 16 local lift-product sign patterns, then reconstructs every `K_v` for `n=7,15,31,63`, two seeds, and both the iid-product and balanced-literal models. It checks the clause partition, edge partition, quotient incidence degree, and entrywise equality with `spectral_probe.blocks`. It additionally enumerates every balanced Fano signing to audit the model distinction.

The four lifted triples form a familiar six-point, four-triple configuration in Steiner-system language. The general matrix concentration theorem is established. A search for direct overlap with this exact block construction remains necessary before any novelty or publication claim.
