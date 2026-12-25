"""Cutting planes vs resolution on thin and thick tubes (2026-12-24). Route (i) of Question T.
Dadush-Tiwari: Tseitin formulas of bounded-degree graphs have quasi-polynomial cutting-planes refutations.
Question: does a cutting-planes SOLVER (Sat4j PBSolverCP) show a different growth than resolution (Sat4j Resolution)
on thin vs thick tubes, plain Tseitin and AND-blinded? Clauses are written as >=1 constraints (standard CNF->PB).
Single-threaded JVM (serial GC, 1 processor). Time limit TLIM per run.
"""
import os, sys, json, math, time, subprocess, tempfile, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tubes_resolution import tube_graph, and_tseitin
from tubes_xor import tseitin

# Set JAVA_BIN to a Java 11+ binary and SAT4J_DIR to the folder holding the Sat4j 2.3.6 jars.
JAVA = os.environ.get("JAVA_BIN", "java")
SAT4J = os.environ.get("SAT4J_DIR", "sat4j")
CP = os.pathsep.join([os.path.join(SAT4J, "org.ow2.sat4j.pb-2.3.6.jar"), os.path.join(SAT4J, "org.ow2.sat4j.core-2.3.6.jar")])
TLIM = 60

def run_pb(cls, nv, solver):
    with tempfile.NamedTemporaryFile("w", suffix=".opb", delete=False) as fh:
        fh.write(f"* #variable= {nv} #constraint= {len(cls)}\n")
        for c in cls:
            # clause l1 v ... v lk  ->  sum lit >= 1, with ~x written as 1 - x: move constants to rhs
            terms, rhs = [], 1
            for l in c:
                if l > 0: terms.append(f"+1 x{l}")
                else: terms.append(f"-1 x{-l}"); rhs -= 1
            fh.write(" ".join(terms) + f" >= {rhs} ;\n")
        path = fh.name
    args = [JAVA, "-XX:+UseSerialGC", "-XX:ActiveProcessorCount=1", "-Xmx1g", "-cp", CP,
            "org.sat4j.pb.LanceurPseudo2007", solver, path]
    t = time.time()
    try:
        out = subprocess.run(args, capture_output=True, text=True, timeout=TLIM).stdout
        res = "UNSAT" if "s UNSATISFIABLE" in out else ("SAT" if "s SATISFIABLE" in out else "?")
        m = re.search(r"conflicts\s*:\s*(\d+)", out)
        conf = int(m.group(1)) if m else None
    except subprocess.TimeoutExpired:
        res, conf = None, None
    os.unlink(path)
    return res, round(time.time() - t, 2), conf

if __name__ == "__main__":
    rows = []
    T0 = time.time()
    plan = {1: [16, 24, 32, 48, 64], 2: [8, 10, 12, 16], 3: [6, 8]}
    for t, ms in plan.items():
        for m in ms:
            T = math.log2(m); k = max(2, math.ceil(t * m / T ** 2))
            G = tube_graph(m, t, k, 7000 + m)
            pl, nv = tseitin(G, m)
            an, nva = and_tseitin(G, m)
            r = dict(t=t, m=m, k=k, tm=t * m)
            for name, (cls, n) in (("plain", (pl, nv)), ("and", (an, nva))):
                for solver in ("CuttingPlanes", "Resolution"):
                    r[f"{name}_{solver}"] = run_pb(cls, n, solver)
            rows.append(r)
            print(r, f"total {time.time()-T0:.0f}s", flush=True)
    json.dump(rows, open(os.path.join(HERE, "tubes_cp.json"), "w"), indent=1)
    print("done %.0fs" % (time.time() - T0))
