# Exact spectral certificates for signed binary Steiner SAT formulas

Research candidate developed from the preceding sparse-polynomial SAT experiments. December 1, 2026.

**Status:** a proved sufficient UNSAT criterion, implemented with exported integer certificates and independently checked on the supplied instances. This is not a complete SAT algorithm, a proof about P versus NP, or an established claim of research novelty. The construction specializes established spectral-refutation ideas to a particular combinatorial family.

## 1. What changed

The earlier method explicitly expanded the multilinear polynomial of a projected clause group. We proved that, on balanced signed Steiner formulas, every first variable choice causes exponential expansion. Keeping that first projection as CNF avoids the immediate expansion, but our compact-resolution control still reached resource limits later.

The present method takes a different computational route: bound the number of violated clauses for **every assignment at once**, using matrices derived from the input. A strictly positive bound proves UNSAT without constructing any existential projection or enumerating assignments.

The new experiments retain the same binary Steiner clause supports. The two supplied positive certificates use **randomized balanced literal signs with seed 1729**, rather than the earlier deterministic lexical signing. Both versions have the same positive/negative occurrence counts, so the earlier polynomial-expansion lower bound applies to these inputs too.

## 2. Certified examples

| Variables | Clauses | Signing | Minimum violated clauses certified | Exported integer witness |
|---:|---:|---|---:|---:|
| 127 | 2,667 | Random balanced, seed 1729 | 8 | 802,601 bytes |
| 255 | 10,795 | Random balanced, seed 1729 | 319 | 6,533,276 bytes |

These integers are lower bounds, not claims that the true minimum is attained. The result is deterministic once the formula and certificate have been supplied. Randomness is used to generate these test formulas, not to decide whether to trust a certificate.

The full input CNFs, integer Gram matrices, exact inequalities, and hashes are included. The independent checker uses no numerical eigensolver, Cholesky routine, SAT search, or random generation. Numerical linear algebra is used only by the producer to propose witnesses, which must then pass exact integer checks.

The initial coarse certificate for the 255-variable instance established at least 273 violations. Summing the individual block bounds rather than their maximum raised this to 290. Retaining exact rational residual bounds rather than rounding each upward to an integer raised it to 319. These are successive bounds on the same input, not different experimental outcomes.

Additional preselected seeds show both successes and limits:

| Variables | Seed 1729 | Seed 42 | Seed 2718 |
|---:|---|---|---|
| 127 | UNSAT; at least 8 violations | Inconclusive | UNSAT; at least 1 violation |
| 255 | UNSAT; at least 319 violations | UNSAT; at least 320 violations | UNSAT; at least 318 violations |

All six runs used randomized balanced signs. The two seed-1729 certificates are exported in full; the other four runs verified their Gram residuals during generation and recorded the results. Lexical balanced, balanced planted, and all-positive controls were also run at n=127 and n=255. The criterion was inconclusive on all six controls. Both planted constructions have directly verified all-true satisfying assignments. In particular, the test did not misclassify these controls as UNSAT.

There is an explicit incompleteness example: random-balanced n=31, seed 1729, is UNSAT according to a completed independent DPLL search, but this certificate criterion is inconclusive. The lexical n=31 DPLL run reached its work cap and remains UNKNOWN; that timeout is not evidence of satisfiability or unsatisfiability.

## 3. Input family and notation

Let V be the nonzero vectors of F_2^t, represented by integers 1 through n=2^t-1. For every unordered triple {a,b,c} with a XOR b XOR c=0, include one clause on those variables, with arbitrary literal signs. This gives

\[
m=\frac{n(n-1)}6,\qquad d=\frac{n-1}2
\]

clauses and occurrences per variable. Every pair occurs in exactly one clause.

Represent a Boolean assignment by x_v in {-1,+1}; +1 means true. A literal in clause c has sign alpha_cv in {-1,+1}, so it is true exactly when alpha_cv x_v=+1. Write

\[
h_v=\sum_{c\ni v}\alpha_{cv},\quad
\tau_c=\prod_{v\in c}\alpha_{cv},\quad H=\sum_v|h_v|.
\]

For distinct a,b, let c(a,b) be the unique clause containing that pair, and define the symmetric, zero-diagonal matrix

\[
J_{ab}=\alpha_{c(a,b),a}\alpha_{c(a,b),b}.
\]

The balanced generator gives each variable floor(d/2) positive and ceil(d/2) negative occurrences; consequently h_v=-1 and H=n.

## 4. An exact clause-count identity

Let U(x) be the number of violated clauses, and put

\[
T(x)=\sum_c\tau_c\prod_{v\in c}x_v.
\]

Expanding each violation indicator gives the exact identity

\[
\boxed{8U(x)=m-h\cdot x+\tfrac12x^T Jx-T(x).}
\tag{1}
\]

The linear term satisfies h dot x <= H. A certified bound lambda_max(-J)<=u implies x^T Jx>=-nu. It remains to bound the cubic term T for all assignments.

## 5. Redistributing the quartic terms into small blocks

For each nonzero v, the pairs

\[
P_v=\{\{a,b\}:a\oplus b=v\}
\]

partition V minus {v}. Define a vector z^(v), indexed by these d pairs, with entry z_ab=x_a x_b, and

\[
L_v(x)=\sum_{\{a,b\}\in P_v}\tau_{\{v,a,b\}}x_ax_b.
\]

Every triple contributes three times to the following sum, so

\[
3T(x)=\sum_v x_vL_v(x),\qquad
T(x)^2\le\frac n9\sum_vL_v(x)^2.
\tag{2}
\]

Construct a symmetric d by d matrix K_v with diagonal zero. For distinct pair indices {a,b} and {c,d}, put

\[
(K_v)_{ab,cd}=\frac12\left(
\tau_{\{a,c,a\oplus c\}}\tau_{\{b,d,b\oplus d\}}
+\tau_{\{a,d,a\oplus d\}}\tau_{\{b,c,b\oplus c\}}
\right).
\tag{3}
\]

Its entries belong to {-1,0,+1}. The matching pairs are disjoint, so every triple in this expression is valid.

**Quartic identity.** For every Boolean assignment,

\[
\boxed{\sum_v L_v(x)^2=3m+\sum_v (z^{(v)})^T K_vz^{(v)}.}
\tag{4}
\]

**Proof.** The square terms contribute nd=3m because x_a^2=x_b^2=1. Every remaining monomial has four distinct indices a,b,c,d with a XOR b XOR c XOR d=0. That four-set has three perfect matchings. Let q_1,q_2,q_3 denote the products of the two clause signs associated with each matching. On the left, its coefficient is 2(q_1+q_2+q_3). On the right, each matching receives the sum of the other two products: the factor 1/2 in (3) is canceled by the two symmetric matrix entries. Summing the three contributions again gives 2(q_1+q_2+q_3). All coefficients agree. QED.

The point of (3) is to avoid using each matching's original coherent outer product as its own bound. The identity moves its contribution to the other pairings. This is an algebraic specialization of the broader quartic-matrix approach to spectral refutation; its literature priority has not been established.

## 6. Sufficient UNSAT criterion

Suppose certified numbers w_v satisfy lambda_max(K_v)<=w_v, and let W=sum_v w_v. Because every z^(v) has squared norm d,

\[
\sum_vL_v(x)^2\le 3m+dW.
\]

Using nd=3m in (2) gives

\[
|T(x)|\le\sqrt{\frac{m(n+W)}3}.
\]

Substituting in (1) proves, simultaneously for all assignments,

\[
\boxed{
U(x)\ge\frac18\left(m-H-\frac{nu}{2}
-\sqrt{\frac{m(n+W)}3}\right).
}
\tag{5}
\]

Thus a strictly positive right-hand side proves UNSAT. A nonpositive right-hand side is **inconclusive**; it does not imply SAT.

If D=2(m-H)-nu, a square-root-free sufficient test is

\[
\boxed{D>0\quad\text{and}\quad3D^2>4m(n+W).}
\tag{6}
\]

For a positive integer k, the stronger statement U(x)>=k follows from

\[
D-16(k-1)>0,
\qquad 3[D-16(k-1)]^2>4m(n+W).
\tag{7}
\]

The strict comparison is necessary because we use the fact that U is an integer.

## 7. How the matrix bounds are certified exactly

For a symmetric integer matrix M, the producer proposes an integer shift r, a positive integer scale q, and an integer matrix C. The checker recomputes

\[
E=q^2(rI-M)-CC^T,\qquad
\delta=\max_i\sum_j|E_{ij}|.
\]

Since E is symmetric, its eigenvalues lie in [-delta,delta]. Since CC^T is positive semidefinite,

\[
\boxed{\lambda_{\max}(M)\le r+\delta/q^2.}
\tag{8}
\]

This argument does not require C to be a correct numerical Cholesky factor. Any proposed integer C either supplies the displayed, exactly checked bound or fails the subsequent test.

The checker applies (8) to M=-J and every K_v. It verifies dimensions, the complete binary Steiner support structure, input SHA-256, and explicit bounds against int64 overflow before the residual matrix multiplications. All final comparisons use Python unbounded integers. It rejects certificate residuals that disagree with its own calculations.

For the supplied files q=2^18 and Q=q^2=68,719,476,736. Write u=u_num/Q and W=W_num/Q, and let

\[
D_{\rm num}=2Q(m-H)-n u_{\rm num}.
\]

The exact version of (7) is

\[
S=D_{\rm num}-16Q(k-1)>0,\qquad
3S^2>4mQ(nQ+W_{\rm num}).
\tag{9}
\]

The exported 255-variable certificate uses k=319 and verifies

\[
926379364036644484668098752512
>
922935036183859605051570913280.
\]

For the 127-variable certificate, k=8 gives

\[
83511770196557975846319651387
>
82621935556741797813946417152.
\]

These large integers are proof data, not numerical estimates.

## 8. Complexity and limits

The construction uses one n by n matrix J and n matrices K_v of dimension d=(n-1)/2. The integer Gram witnesses contain O(n^3) entries. With conventional matrix multiplication, verification takes O(n^4) integer arithmetic operations; its bit complexity is polynomial in n and the certificate entry bit length. The complete CNF has O(n^2 log n) input bits.

This gives polynomial-size, polynomially checkable certificates **when this criterion succeeds**. It does not establish that every UNSAT formula, or even every UNSAT signing of this Steiner family, has a successful certificate of this form. The current implementation rejects inputs outside the specified complete binary Steiner family. It does not return SAT when the certificate fails.

Balanced planted satisfiable controls are especially useful: they have the same support and degree balance as the refuted inputs, but a checked all-true satisfying assignment. Therefore support size and balance alone cannot guarantee a contradiction. The actual signed matrices matter.

No comparison with a leading industrial SAT solver has been performed. The experiments establish correct certificates and a route around the earlier explicit-expansion obstruction; they do not establish a state-of-the-art speed advantage.

## 9. Originality assessment and related work

The potentially interesting contribution is the explicit block construction (3)-(4) for binary Steiner inputs, its exact implementation, and the resulting comparison with unavoidable sparse-polynomial expansion. We derived these formulas in this investigation. We have not established that the construction or its equivalent is absent from prior literature.

Substantial foundations are known:

1. Feige and Ofek, **Easily refutable subformulas of large random 3CNF formulas**, Theory of Computing 3 (2007), 25-43. Spectral UNSAT certificates for dense random 3-CNF are established. <https://www.theoryofcomputing.org/articles/v003a002/> DOI: 10.4086/toc.2007.v003a002.
2. d'Orsi and Trevisan, **A Ihara-Bass Formula for Non-Boolean Matrices and Strong Refutations of Random CSPs**, CCC 2023. Its introduction explicitly describes Cauchy-Schwarz, reduction from cubic to quartic forms, and matrix flattening. These broad steps must not be presented as new. <https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CCC.2023.27>
3. Chan, d'Orsi, and Xu, **Strongly Refuting Random CSP without Literals**, arXiv:2604.27336 (2026). General spectral and sum-of-squares refutation theory remains active and extensive. <https://arxiv.org/abs/2604.27336>
4. Olson, Soundy, and Schroeder, **Exploring 3-CNF Formulas Generated From Partial Steiner Triple Systems**, presented at Pragmatics of SAT 2026. Steiner-derived SAT inputs themselves are already studied. <https://www.pragmaticsofssat.org/2026/>
5. van Dijk, Ehlers, and Biere, **Revisiting Decision Diagrams for SAT** (2018). Compact BDD/ZDD variable elimination is prior work; the separate CNF control in this package is not claimed to be novel. <https://www.tvandijk.nl/pdf/2018satdd.pdf>
6. Allen, O'Donnell, and Witmer, **How to refute a random CSP** (2015). General random-CSP refutation and the cubic-to-quartic spectral approach predate this experiment. <https://www.cs.cmu.edu/~odonnell/papers/random-csp-refutation.pdf>

An appropriate current description is **a reproducible specialized research candidate with a proved certificate rule**. A publication claim requires a closer comparison with existing matrix constructions, a clear statement of any genuine difference, and external mathematical review. No submission or publication has been made.

## 10. A structural extension and its probability caveat

The companion `TRIANGLE_AUDIT.md` proves that, for a fixed v, each K_v decomposes into edge-disjoint triangle contributions indexed by triples of the quotient F_2^t / <v>. Each quotient triple lifts to four original clauses. If their cubic-sign product is -1, its three matrix entries vanish; if it is +1, it contributes a signed triangle whose three edge signs multiply to +1.

For **independent** original clause products, these triangle contributions are independent for a fixed v, have mean zero, norm at most 2, and variance sum ((d-1)/2)I. This admits a standard matrix-Bernstein tail bound. Exact per-variable balance introduces dependencies between clause products, so the independent-model probability bound must not be used as a proof of a success rate for the balanced generator. The exported deterministic certificates remain valid regardless of those dependencies.
