"""CaDiCaL effort on random partial PG Steiner formulas vs uniform random 3-SAT with the
same n and m (iid signs).  Output: cdcl_hardness.json"""
import json, multiprocessing as mp, sys, time
from sparse_common import partial_steiner, uniform_3sat

def solve(cnf, q):
    from pysat.solvers import Solver
    t0 = time.perf_counter()
    with Solver(name="cadical153", bootstrap_with=[list(c) for c in cnf]) as s:
        res = s.solve(); st = s.accum_stats(); model = s.get_model() if res else None
    if res:
        val = {abs(l): l > 0 for l in model}
        assert all(any(val[abs(l)] == (l > 0) for l in c) for c in cnf)
    q.put({"result": "SAT" if res else "UNSAT", "seconds": time.perf_counter() - t0,
           "conflicts": st.get("conflicts")})

def run(cnf, timeout):
    q = mp.Queue(); p = mp.Process(target=solve, args=(cnf, q)); p.start(); p.join(timeout)
    if p.is_alive(): p.terminate(); p.join(); return {"result": "TIMEOUT", "seconds": timeout, "conflicts": None}
    return q.get()

if __name__ == "__main__":
    timeout = float(sys.argv[1]) if len(sys.argv) > 1 else 300
    rows = []
    for density in (6, 10, 20, 40):
        for t in (6, 7, 8, 9):
            n = (1 << t) - 1; m = density * n
            if m > n * (n - 1) // 6: continue
            for seed in (1, 2, 3):
                for family in ("partial_steiner", "uniform"):
                    cnf = partial_steiner(t, m, seed)[1] if family == "partial_steiner" else uniform_3sat(n, m, seed)[1]
                    r = {"family": family, "n": n, "m": m, "density": density, "seed": seed, **run(cnf, timeout)}
                    rows.append(r); print(json.dumps(r), flush=True)
                    json.dump({"timeout": timeout, "runs": rows}, open("cdcl_hardness.json", "w"), indent=1)
