"""CaDiCaL effort on random partial PG Steiner formulas vs uniform random 3-SAT with the
same n and m (iid signs).  Output: cdcl_hardness.json"""
import json, multiprocessing as mp, os, sys, time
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
    """Run the solver in a child process. Never blocks past timeout: a crashed child
    (no result queued) is reported as ERROR with its exit code instead of hanging."""
    q = mp.Queue(); p = mp.Process(target=solve, args=(cnf, q)); p.start(); p.join(timeout)
    if p.is_alive():
        p.terminate(); p.join()
        return {"result": "TIMEOUT", "seconds": timeout, "conflicts": None}
    try:
        return q.get(timeout=10)
    except Exception:
        return {"result": "ERROR", "exitcode": p.exitcode, "seconds": None, "conflicts": None}

def save(rows, timeout):
    tmp = "cdcl_hardness.json.tmp"           # atomic write: never leave a truncated JSON
    with open(tmp, "w") as f: json.dump({"timeout": timeout, "runs": rows}, f, indent=1)
    os.replace(tmp, "cdcl_hardness.json")

if __name__ == "__main__":
    timeout = float(sys.argv[1]) if len(sys.argv) > 1 else 300
    rows = []                                # resumable: keep finished cells of the same timeout
    if os.path.exists("cdcl_hardness.json"):
        old = json.load(open("cdcl_hardness.json"))
        if old.get("timeout") == timeout: rows = old["runs"]
    done = {(r["family"], r["n"], r["density"], r["seed"]) for r in rows}
    for density in (6, 10, 20, 40):
        for t in (6, 7, 8, 9):
            n = (1 << t) - 1; m = density * n
            if m > n * (n - 1) // 6: continue
            for seed in (1, 2, 3):
                for family in ("partial_steiner", "uniform"):
                    if (family, n, density, seed) in done: continue
                    cnf = partial_steiner(t, m, seed)[1] if family == "partial_steiner" else uniform_3sat(n, m, seed)[1]
                    r = {"family": family, "n": n, "m": m, "density": density, "seed": seed, **run(cnf, timeout)}
                    rows.append(r); print(json.dumps(r), flush=True); save(rows, timeout)
