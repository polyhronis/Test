# Response to the independent audit of commit 0379b99

Applied to the latest version (newer results from 0fc6053 and the completed CDCL sweep are kept).

| # | Audit finding | Resolution |
|---|---|---|
| 1 | Lemma must quantify over nonempty S; middle-range sum dropped an s-dependent factor; justify 3s ≤ n | Lemma 2 now says "nonempty"; the middle range is bounded by n·Σ_{s≥21} s² q^s = O_Δ(n^{-1.1}) with q = 252·3^{1/5}Δn^{-1/10}; 3s ≤ n is justified by s ≤ min(m, r) (Δ ≤ 1/3 uses m, otherwise r ≤ n/3). |
| — | Extension to any STS | Lemma 2 and Theorem 3 are now stated and proved for random sub-families of any Steiner triple system (the proof only uses that two points lie on at most one line and M = n(n−1)/6). |
| 2 | Asymptotic scope; CDCL implication | Remark after Theorem 3 gives r at Δ=6 (n/758630307433807872; r/10 ≈ 6.7e-17 at n=511), states the theorem explains nothing quantitative about the observed timeouts, and restricts the algorithmic consequence to procedures simulated by resolution; CaDiCaL's default pre/inprocessing is explicitly not claimed. |
| 3 | Empirical language | Tables and text now say "observations", "TO is neither SAT nor UNSAT", no asymptotic rate claimed; the untested m ≤ 4.2n "SAT regime" claim was removed; nonpositive criterion = UNKNOWN. |
| 4 | n^{3/2} threshold is heuristic; label floating results | Section "Heuristic picture" separates proved regimes from heuristics; sweep results are labelled "numerically positive" / "nonpositive", never "certified". A *proved* sufficient condition is now Theorem 6 / Corollary 7 (retention model). |
| 5 | cdcl_hardness.py run() can hang if the worker crashes | Fixed: bounded q.get(timeout=10), ERROR result with exit code, atomic writes, resumable runs. Regression test: a crashing worker now returns ERROR in ~10 s. Completed results were retained (the sweep had finished without crashes). |
| 6 | independent_check.py int64 row-sum overflow | Fixed: guard now bounds s·(Q(|r|+max|M|)+s·max|C|²) < 2^62 and row sums are computed with Python integers. The audit's counterexample (7×7, C = 2^29) is rejected. Both certificates re-verified: ≥ 8 (n=127) and ≥ 319 (n=255). |
| — | Prior work | Comparison table added (Section 9). arXiv.org, dagstuhl.de and pragmaticsofssat.org are blocked by this environment's network policy, so Olson–Soundy–Schroeder, Chan–d'Orsi–Xu and Scheder are marked "not read"; no novelty is claimed. My earlier remark that pragmaticsofssat.org looked like a typo was wrong. |

## Candidate new theorem for challenge: Theorem 6 + Corollary 7 (sparse-steiner.tex, Section 6)

Retention model on PG(t−1,2) (each line kept independently with probability ρ, iid literal signs).
With L = log(6n²/δ), with probability ≥ 1 − δ the polynomial-time criterion (3) certifies, for every x,

    8U(x) ≥ m − (1+√2) n √(ρdL) − (4/3) nL − √( nm/3 + (n²d/9)(ρ√((d−1)L) + (4/3)L) ).

For ρ = κ√(L/n), δ = 1/n and κ > κ₀ = (√2 + √(2+32/3))/2 ≈ 2.487 this is strong refutation:
U ≥ (1 − √(√2/κ + 8/(3κ²)) − o(1))·m/8 for all assignments.

Proof ingredients: K_s = sum of independent Pasch pieces with E X = 0, E X² = ρ² I, ‖X‖ ≤ 2 (Lemma 5);
matrix Bernstein (Tropp, Thm 1.4) for −J (σ² = 2ρd, R = 2) and each K_s (σ² = ρ²(d−1)/2, R = 2);
scalar Bernstein for h_v; Chernoff for m.

Validation (validate_theorem.py → validate_theorem.json): exact moment enumeration; soundness of the
criterion against exhaustive optima on 236 small formulas; Monte Carlo of bounds (a)–(c) at n = 255–1023.

Points I would most like challenged: (i) the use of λ_max(Y) ≤ R = 2 for −ξJ_ℓ and for the Pasch
pieces; (ii) the claim that the four lifted lines of distinct quotient lines are disjoint (independence);
(iii) the limit constants in Corollary 7; (iv) whether AOW / d'Orsi–Trevisan / Chan–d'Orsi–Xu already
cover random sub-supports of PG with comparable constants.

## Addendum

Corollary 8 (fixed-m model): by conditioning the retention model on its mode m (probability >= 1/(M+1)), Theorem 6 (a)-(c) and the bound (5) hold for F(PG, m) with rho = m/(M+1) and L replaced by log(n^4/delta). This closes the fixed-m half of the former open problem (i).
