# A bound for the proposed SAT elimination method

Prepared for Paul Apostolakis, December 1, 2026.

## Result

The explicit sparse-polynomial elimination method cannot have a polynomial worst-case bound for arbitrary SAT inputs. There is a concrete infinite family of signed 3-CNF inputs for which **every choice of the first eliminated variable** requires a projected multilinear polynomial with exponentially many nonzero terms.

The result holds for a SAT-decision projection, not only for exact solution counting. It concerns a specified representation and mandatory elimination step. It does not establish P != NP, and it does not rule out other SAT algorithms, preprocessing rules, or compact representations.

## Theorem

For every integer t >= 3, put n=2^t-1. There is a 3-CNF H_t with

\[
m=\frac{n(n-1)}6
\]

clauses, with every variable occurring in both polarities, such that the following holds.

Choose any variable v. Let J_v be the conjunction of all original clauses containing v, and let R_v be the Boolean indicator of its existential projection:

\[
R_v=\mathbf1[\exists v\;J_v].
\]

Write R_v as its unique multilinear polynomial over the rationals in the remaining original variables, using the relations x_i^2=x_i. If s(R_v) is the number of nonzero monomials, then

\[
\boxed{
s(R_v)\ge
\left(2^{(n-3)/4}-1\right)
\left(2^{(n+1)/4}-1\right)
\ge 2^{(n-5)/2}.
}
\]

Thus an algorithm that materializes this projected polynomial explicitly requires at least this many entries at its first elimination, regardless of variable order.

## Proof

### 1. Arrange the clause supports

Let V be the set of nonzero t-bit vectors, labeled 1 through 2^t-1. For every unordered triple

\[
\{a,b,a\oplus b\},
\]

include one clause on the corresponding three Boolean variables. Here XOR operates on the vector labels, not on their assigned truth values.

Two distinct nonzero labels determine exactly one triple. Each triple accounts for three unordered pairs, so there are n(n-1)/6 triples. This is the classical binary vector-space construction of a Steiner triple system [1].

Fix any variable label v. The map a -> a XOR v is a fixed-point-free involution of V without v. It partitions the other n-1 labels into

\[
d=\frac{n-1}{2}
\]

disjoint pairs. The d clauses containing v each use one such pair.

### 2. Give every variable both signs

Order the triples lexicographically. For each variable separately, give its first

\[
p=\lfloor d/2\rfloor=(n-3)/4
\]

occurrences a positive sign and its remaining

\[
q=\lceil d/2\rceil=(n+1)/4
\]

occurrences a negative sign. Signs are properties of individual occurrences, so choices for different variables do not conflict. Because t >= 3, p and q are both positive.

Fix any first pivot v. In the p clauses containing v positively, remove that literal and take the product of the remaining signed two-literal OR indicators; call it A. Form B similarly from the q clauses containing v negatively.

The variable pairs are disjoint across the entire bucket. Therefore A and B depend on disjoint sets of variables, and their two-variable factors also have disjoint supports.

Conditioning on v gives J_v(0)=A and J_v(1)=B. Consequently,

\[
\boxed{R_v=A\lor B=A+B-AB.}
\]

The last equality holds for the 0-or-1 indicator values and therefore for their unique multilinear representatives.

### 3. Count terms that cannot cancel

The four possible signed two-variable OR indicators are

\[
a+b-ab,\qquad 1-b+ab,\qquad 1-a+ab,\qquad 1-ab.
\]

Each has at least two nonzero terms. Since each factor uses its own disjoint pair, choosing different monomials from the factors always produces different global supports. Thus

\[
s(A)\ge2^p,\qquad s(B)\ge2^q.
\]

Write

\[
A=a_0+A',\qquad B=b_0+B',
\]

where A' and B' have no constant term. The constant coefficients a_0=A(0) and b_0=B(0) belong to {0,1}. Expanding the existential projection gives

\[
R_v=(a_0+b_0-a_0b_0)
 +(1-b_0)A'
 +(1-a_0)B'
 -A'B'.
\]

Every product of a nonconstant monomial from A' and one from B' contains variables from both disjoint blocks. Its support uniquely determines both source monomials by intersection with the blocks. No two such products collide, and none can coincide with a constant or a term using just one block. Therefore none of the mixed terms cancel.

It follows that

\[
\begin{aligned}
s(R_v)
&\ge s(A')s(B')\\
&\ge(s(A)-1)(s(B)-1)\\
&\ge(2^p-1)(2^q-1)\\
&\ge2^{p-1}2^{q-1}\\
&=2^{d-2}=2^{(n-5)/2}.
\end{aligned}
\]

The sharper displayed bound follows by substituting the exact p and q. Every first variable has the same disjoint-pair and sign-balance properties, completing the proof.

### 4. Why these are compulsory coefficients

Every function on a Boolean cube has a unique multilinear representative over the rationals. To prove uniqueness, write a multilinear polynomial that vanishes on the cube as U+xW. Evaluation at x=0 shows U vanishes; evaluation at x=1 shows W vanishes. Induction shows every coefficient is zero.

Thus no alternative expanded multilinear formula in the same variables can have fewer nonzero coefficients for this projected function. This statement does not apply to factored formulas, circuits, new auxiliary variables, or other representations.

## Input length and the polynomial claim

Under an explicit variable-index encoding, these inputs have

\[
L=\Theta(n^2\log n)
\]

bits. Their mandatory projected support for the specified method is

\[
2^{\Omega(n)}
=2^{\Omega(\sqrt{L/\log L})}.
\]

For any fixed exponent c and constant K, the logarithm of K L^c grows only as O(log n), while the logarithm of the lower bound grows linearly in n. Hence, along this infinite family, the required support eventually exceeds K L^c.

This disproves a universal polynomial space or time bound for the method that explicitly materializes the projected multilinear polynomial. It is a mathematical lower bound, independent of measured machine speed.

## The original counting implementation is also covered

The previous program uses summation rather than existential OR:

\[
E_vJ_v=A+B.
\]

For any literal signing, if v has p positive and q negative occurrences, then A and B still have disjoint variable sets. Their only possible common monomial is the constant, whose coefficients cannot cancel. Thus

\[
s(A+B)\ge2^p+2^q-1
\ge3\cdot2^{(n-3)/4}-1.
\]

For the all-positive signing there is an exact count. Set

\[
P=\prod_{i=1}^d(a_i+b_i-a_ib_i).
\]

Then J_v=v+(1-v)P has exactly 1+2*3^d terms and E_vJ_v=1+P has exactly 1+3^d.

The actual counting code constructs the joint dictionary before summing. Every first bucket is satisfiable on either pivot value, so an early zero-polynomial check cannot bypass its expansion. Resource caps can stop the computation with UNKNOWN; they do not make it a polynomial-time SAT decision algorithm.

## What was executed

The counting experiment checked 69 completed first-variable choices, comparing full coefficient dictionaries with independently constructed branch products. The all-positive n=3,7,15 cases gave joint supports 7,55,4375 and summed supports 4,28,2188 for every pivot. A bounded n=31 run stopped at a 100000-term cap; the theoretical full support was not allocated.

The separate SAT-only program checked every first variable of the balanced signed n=7 and n=15 formulas. It independently enumerated the projected Boolean truth tables and applied a Boolean-lattice Mobius transform, comparing every resulting coefficient with A+B-AB.

| Variables | Original clauses | First-variable choices checked | Actual existential support range | Proven lower bound |
|---:|---:|---:|---:|---:|
| 7 | 7 | 7 | 7–39 | 3 |
| 15 | 35 | 15 | 391–2295 | 105 |

The comparison covered 246208 projected truth-table assignments. Both small formulas were also checked globally: they have 38 and 25 satisfying assignments, respectively. Their being satisfiable does not force an elimination method to avoid its mandatory expansion.

Larger theoretical bounds are:

| Variables | Original clauses | First projected support, at least | Basis |
|---:|---:|---:|---|
| 31 | 155 | 32385 | Proved formula; not materialized |
| 63 | 651 | 2147385345 | Proved formula; not materialized |
| 127 | 2667 | 9223372030412324865 | Proved formula; not materialized |

Source and input hashes are recorded in the result files. An independent audit rechecked the coefficient dictionaries, support counts, sign balance, source/results bindings, and the handling of the capped run.

## A compact alternative exists for the first projection

The representation restriction matters. Write A as the conjunction of p two-literal clauses C_i, and B as the conjunction of q two-literal clauses D_j. Distributivity gives

\[
(\bigwedge_i C_i)\lor(\bigwedge_j D_j)
=\bigwedge_{i,j}(C_i\lor D_j).
\]

This is only pq clauses, each of width four. For n=63, the same first projected function requiring at least 2147385345 expanded polynomial terms has a 240-clause CNF representation.

Thus changing the representation avoids this particular first-step expansion. No bound on all subsequent elimination steps for arbitrary inputs has been established. Keeping an arithmetic or Boolean expression factored likewise avoids the mandatory expansion used by this lower-bound proof.

## Reproduce

Python 3.10 or later; standard library only:

    python3 sat_projection_bound.py
    python3 steiner_bound.py --engine reference/algebra_lab.py --output steiner-results.json

The standalone SAT-only program has no dependency on the prior solver. The supplied reference copy of that solver is used by the counting comparison. Re-running changes measured times and result hashes; old audit hashes apply only to their named files.

## References and originality

1. Donald L. Kreher, *Combinatorics and Graph Theory*, Theorem 5.10, vector-space construction of Steiner triple systems. [Author's course notes](https://pages.mtu.edu/~kreher/ABOUTME/syllabus/MA4209notes.pdf).
2. Rina Dechter, *Bucket elimination: A unifying framework for reasoning*, Artificial Intelligence 113 (1999), 41–85. [Author-hosted paper](https://ics.uci.edu/~dechter/publications/r76A.pdf).

The combinatorial construction and elimination framework are established. The particular support-bound argument is proved explicitly here, but research-publication novelty has not been established. There is no claim of a P-versus-NP resolution.
