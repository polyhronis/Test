"""Generate sparse-results.tex from spectral_threshold.json and cdcl_hardness.json."""
import json, statistics
from collections import defaultdict
spec = json.load(open("spectral_threshold.json"))
cd = json.load(open("cdcl_hardness.json"))
out = []
g = defaultdict(list)
for r in spec: g[(r["n"], r["c"])].append(r)
out.append(r"""\paragraph{Spectral threshold.}
For each $n$ and each $c$ we drew three formulas $\mathcal F(t,\lfloor c\,n^{3/2}\rceil)$ and
evaluated the right side of~\eqref{eq:crit} with floating-point eigenvalues
(\texttt{numpy.linalg.eigvalsh}). A positive value is reported as \emph{numerically
positive}: it is not a certificate, since no rounding-error bound was checked. A nonpositive
value means only that the criterion is inconclusive (UNKNOWN), not that the formula is
satisfiable.
\begin{table}[h]\centering
\begin{tabular}{rrrrl}\toprule
$n$ & $c$ & $m$ & $m/n$ & lower bound on $\min_x U(x)$ (3 seeds)\\\midrule""")
for (n, c), rs in sorted(g.items()):
    bs = ", ".join("%.0f" % r["bound"] for r in rs)
    mark = r"\textbf{num.\ positive}" if all(r["certified"] for r in rs) else ("mixed" if any(r["certified"] for r in rs) else "nonpositive")
    out.append(r"%d & %.2f & %d & %.1f & %s \quad %s\\" % (n, c, rs[0]["m"], rs[0]["density"], bs, mark))
out.append(r"\bottomrule\end{tabular}\caption{Numerical value of the criterion~\eqref{eq:crit} (lower bound on violated clauses if exact) on fixed-$m$ random PG sub-families, $m=\mathrm{round}(c\,n^{3/2})$.}\label{tab:spec}\end{table}")
thr = []
for n in sorted({k[0] for k in g}):
    cs = sorted(c for (nn, c) in g if nn == n)
    ok = [c for c in cs if all(r["certified"] for r in g[(n, c)])]
    bad = [c for c in cs if not any(r["certified"] for r in g[(n, c)])]
    if ok: thr.append("$n=%d$: $%.2f<c^*\\le%.2f$ ($m^*/n\\approx%.0f$--$%.0f$)" % (
        n, max(c for c in bad if c < min(ok)), min(ok),
        max(c for c in bad if c < min(ok)) * n ** .5, min(ok) * n ** .5))
    else: thr.append("$n=%d$: not reached for $c\\le%.2f$" % (n, max(cs)))
out.append("Smallest grid value $c$ with all three seeds numerically positive: " + "; ".join(thr) +
           r". These are observations on a coarse grid with three seeds, not estimates of an asymptotic constant; for $n=127$ the grid stops at the complete system ($c\approx1.86$).")
h = defaultdict(list)
for r in cd["runs"]: h[(r["density"], r["n"], r["family"])].append(r)
out.append(r"""
\paragraph{CDCL effort.}
CaDiCaL 1.5.3 (via PySAT), timeout %d\,s, three seeds per cell; satisfying models were
checked against the clauses. Entries are the median number of conflicts; TO means the
solver hit the time limit, which is neither SAT nor UNSAT. These are observations at four
sizes and three seeds; they do not establish an asymptotic growth rate.
\begin{table}[h]\centering
\begin{tabular}{rrlll}\toprule
$m/n$ & $n$ & partial Steiner & uniform 3-SAT & results\\\midrule""" % cd["timeout"])
def med(rs):
    if any(r["result"] == "TIMEOUT" for r in rs):
        k = sum(r["result"] == "TIMEOUT" for r in rs); return "TO (%d/%d)" % (k, len(rs))
    return "%d" % statistics.median(r["conflicts"] for r in rs)
for (dens, n) in sorted({(k[0], k[1]) for k in h}):
    p, u = h.get((dens, n, "partial_steiner"), []), h.get((dens, n, "uniform"), [])
    res = sorted({r["result"] for r in p + u})
    out.append(r"%d & %d & %s & %s & %s\\" % (dens, n, med(p) if p else "--", med(u) if u else "--", "/".join(res)))
out.append(r"\bottomrule\end{tabular}\caption{CDCL conflicts on partial Steiner-line formulas vs.\ uniform random 3-SAT with the same $n,m$.}\label{tab:cdcl}\end{table}")
open("sparse-results.tex", "w").write("\n".join(out) + "\n")
print("\n".join(out))
