"""Independent RUP check of CaDiCaL's refutations (deletions ignored, which is sound for RUP).

Every added lemma must follow from the clauses so far by unit propagation, and the
proof must derive the empty clause. Any lemma that is not RUP is reported (RAT is not accepted).
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "package"))
from spectral_common import read_dimacs
from pysat.solvers import Solver

def propagates_to_conflict(clauses, assumption):
    val = {}
    for l in assumption:
        if val.get(abs(l)) == (l < 0): return True
        val[abs(l)] = l > 0
    changed = True
    while changed:
        changed = False
        for c in clauses:
            unassigned, sat = [], False
            for l in c:
                v = val.get(abs(l))
                if v is None: unassigned.append(l)
                elif v == (l > 0): sat = True; break
            if sat: continue
            if not unassigned: return True
            if len(unassigned) == 1:
                l = unassigned[0]; val[abs(l)] = l > 0; changed = True
    return False

for n in (127, 255):
    _, cnf = read_dimacs(HERE.parent / "package" / "certificates" / f"random_balanced-n{n}-seed1729.cnf")
    with Solver(name="cadical153", bootstrap_with=[list(c) for c in cnf], with_proof=True) as s:
        assert s.solve() is False; proof = s.get_proof()
    db = [list(c) for c in cnf]; empty = False; checked = 0
    for line in proof:
        if line.startswith("d "): continue
        lemma = [int(x) for x in line.split()][:-1]
        assert propagates_to_conflict(db, [-l for l in lemma]), f"non-RUP lemma {lemma}"
        checked += 1; db.append(lemma)
        if not lemma: empty = True; break
    print(f"n={n}: {checked} lemmas RUP-verified, empty clause derived: {empty}")
    assert empty
