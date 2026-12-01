"""Run CaDiCaL 1.5.3 (via PySAT) on the same Steiner instances the spectral note uses.

Usage (from repo root):  python3 steiner-spectral/experiments/solver_baseline.py [timeout_s]
Writes steiner-spectral/experiments/solver_baseline.json
"""
import json, multiprocessing as mp, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "package"))
from spectral_common import generate  # the package's own instance generator

def solve(cnf, q):
    from pysat.solvers import Solver
    t0 = time.perf_counter()
    with Solver(name="cadical153", bootstrap_with=[list(c) for c in cnf]) as s:
        sat = s.solve()
        model = s.get_model() if sat else None
        st = s.accum_stats()
    if sat:  # check the model against the original clauses
        val = {abs(l): l > 0 for l in model}
        assert all(any(val[abs(l)] == (l > 0) for l in c) for c in cnf)
    q.put({"result": "SAT" if sat else "UNSAT", "seconds": time.perf_counter() - t0,
           "conflicts": st.get("conflicts"), "decisions": st.get("decisions")})

def run(cnf, timeout):
    q = mp.Queue(); p = mp.Process(target=solve, args=(cnf, q)); p.start(); p.join(timeout)
    if p.is_alive():
        p.terminate(); p.join(); return {"result": "TIMEOUT", "seconds": timeout}
    return q.get()

if __name__ == "__main__":
    timeout = float(sys.argv[1]) if len(sys.argv) > 1 else 1800
    rows = []
    for t in (5, 6, 7, 8):
        for mode, seeds in (("random_balanced", (1729, 42, 2718)), ("lexical_balanced", (1729,)),
                            ("balanced_planted", (1729,))):
            for seed in seeds:
                n, cnf = generate(t, seed, mode)
                r = {"n": n, "m": len(cnf), "mode": mode, "seed": seed, **run(cnf, timeout)}
                rows.append(r); print(json.dumps(r), flush=True)
                (HERE / "solver_baseline.json").write_text(json.dumps(
                    {"solver": "CaDiCaL 1.5.3 via PySAT", "timeout_seconds": timeout, "runs": rows}, indent=2) + "\n")
