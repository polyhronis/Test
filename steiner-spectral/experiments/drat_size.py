"""Size of CaDiCaL's DRAT refutation for the two certified instances (vs the spectral certificate)."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "package"))
from spectral_common import read_dimacs
from pysat.solvers import Solver
out = []
for n in (127, 255):
    path = HERE.parent / "package" / "certificates" / f"random_balanced-n{n}-seed1729.cnf"
    _, cnf = read_dimacs(path)
    with Solver(name="cadical153", bootstrap_with=[list(c) for c in cnf], with_proof=True) as s:
        assert s.solve() is False
        proof = s.get_proof()
    lemmas = [l for l in proof if not l.startswith("d ")]
    text = "\n".join(proof) + "\n"
    row = {"n": n, "drat_lines": len(proof), "added_lemmas": len(lemmas), "drat_text_bytes": len(text.encode())}
    out.append(row); print(row)
(HERE / "drat_size.json").write_text(json.dumps(out, indent=2) + "\n")
