"""Can the XOR (parity / Gaussian elimination) sense tell thin tubes from thick tubes? (2026-12-24)

Two readings, on the same tube graphs as tubes_resolution.py:
 R1 cost reading: CryptoMiniSat 5 with Gauss (--autodisablegauss 0) vs without (--xor 0),
    on plain Tseitin(G) and on AND-substituted Tseitin(G). Time limit per run.
 R2 structure reading: the XOR sense's own local simplification. In the parity system of Tseitin(G),
    a vertex of degree 2 says x_e + x_f = c: one variable is eliminated (a chain collapses).
    Repeat until no degree-2 vertex is left; report remaining variables / original variables.
    Expected: thin tubes (t = 1) collapse to ~1.5m variables; thick tubes keep most of them.
    For AND-Tseitin, the XOR sense first has to see the XORs; we report whether CMS's Gauss changes the cost.
Light: one process, CMS runs sequentially.
"""
import os, sys, json, time, math, subprocess, tempfile, itertools, random
import networkx as nx

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tubes_resolution import tube_graph, and_tseitin

import shutil
CMS = os.environ.get("CMS_BIN") or shutil.which("cryptominisat5") or "cryptominisat5"  # CryptoMiniSat 5 binary
TLIM = 40

def tseitin(G, seed):
    rng = random.Random(seed)
    edges = list(G.edges)
    eid = {frozenset(e): i + 1 for i, e in enumerate(edges)}
    nodes = list(G.nodes)
    ch = {v: rng.randint(0, 1) for v in nodes}
    if sum(ch.values()) % 2 == 0:
        ch[nodes[0]] ^= 1
    cls = []
    for v in nodes:
        inc = [eid[frozenset((v, u))] for u in G.neighbors(v)]
        for signs in itertools.product((0, 1), repeat=len(inc)):
            if sum(signs) % 2 == ch[v]:
                continue
            cls.append([(-x if s else x) for x, s in zip(inc, signs)])
    return cls, len(edges)

def xor_core(G):
    """eliminate degree-2 vertices of the parity system (merge their two edges); count remaining edge variables."""
    M = nx.MultiGraph(G)
    changed = True
    while changed:
        changed = False
        for v in list(M.nodes):
            if v in M and M.degree(v) == 2:
                nb = [u for u in M.neighbors(v)]
                if len(nb) == 2 and nb[0] != v:
                    M.remove_node(v)
                    M.add_edge(nb[0], nb[1])
                    changed = True
    return M.number_of_edges()

def run_cms(cls, nv, gauss):
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as fh:
        fh.write(f"p cnf {nv} {len(cls)}\n")
        for c in cls:
            fh.write(" ".join(map(str, c)) + " 0\n")
        path = fh.name
    args = [CMS, "--verb", "0", f"--maxtime={TLIM}"] + (["--autodisablegauss", "0"] if gauss else ["--xor", "0"])
    t = time.time()
    try:
        out = subprocess.run(args + [path], capture_output=True, text=True, timeout=TLIM + 30).stdout
        res = "UNSAT" if "UNSATISFIABLE" in out else ("SAT" if "s SATISFIABLE" in out else None)
    except subprocess.TimeoutExpired:
        res = None
    dt = time.time() - t
    os.unlink(path)
    return res, round(dt, 2)

if __name__ == "__main__":
    rows = []
    T0 = time.time()
    plan = {1: [16, 32, 48, 64, 96], 2: [8, 12, 16, 20, 24], 3: [6, 8, 10, 12]}
    for t, ms in plan.items():
        for m in ms:
            T = math.log2(m)
            k = max(2, math.ceil(t * m / T ** 2))
            G = tube_graph(m, t, k, 7000 + m)
            pl, nv = tseitin(G, m)
            an, nva = and_tseitin(G, m)
            r = dict(t=t, m=m, k=k, nodes=G.number_of_nodes(), edge_vars=nv,
                     xor_core=xor_core(G), core_frac=round(xor_core(G) / nv, 3), core_over_1p5m=round(xor_core(G) / (1.5 * m), 2))
            r["plain_gauss"] = run_cms(pl, nv, True)
            r["plain_nogauss"] = run_cms(pl, nv, False)
            r["and_gauss"] = run_cms(an, nva, True)
            r["and_nogauss"] = run_cms(an, nva, False)
            rows.append(r)
            print(r, f"total {time.time()-T0:.0f}s", flush=True)

    json.dump(rows, open(os.path.join(HERE, "tubes_xor.json"), "w"), indent=1)
    print("done %.0fs" % (time.time() - T0))
