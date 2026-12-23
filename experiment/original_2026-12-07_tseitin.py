# Recovered verbatim from the Claude Code chat log of 7 Dec 2026, 20:36 UTC
# (session 8df3a5a4, project "LLama.cpp files"; the script was written to a temporary scratchpad that no longer exists).
# Only change: the two m-lists that were run one after the other (12..36, then 40..96 via sed) are joined into one.
# Theorem D check: Tseitin formulas on subdivided cubic expanders X_m (chain length k from Theorem C, d = 2).
# Prediction (Itsykson-Smirnov 2026 + Lemma 2): every resolution refutation, hence every CDCL run, needs 2^{Omega(m)}
# with m = Theta(n^{1/2} log n); Gaussian elimination solves them in polynomial time.
import networkx as nx, math, time, sys, numpy as np
from pysat.solvers import Solver
d = 2.0
def tseitin(m, seed):
    X = nx.random_regular_graph(3, m, seed=seed)
    k = max(2, math.ceil((m / math.log2(m) ** d) ** (1 / (d - 1))))
    G = nx.Graph(); nid = m
    for u, v in X.edges():
        prev = u
        for _ in range(k): G.add_edge(prev, nid); prev = nid; nid += 1
        G.add_edge(prev, v)
    eid = {e: i + 1 for i, e in enumerate(G.edges())}
    var = lambda a, b: eid.get((a, b)) or eid[(b, a)]
    cls = []
    for v in G.nodes():
        es = [var(v, u) for u in G.neighbors(v)]
        charge = 1 if v == 0 else 0                      # total charge odd -> unsatisfiable
        for mask in range(1 << len(es)):                 # forbid assignments with wrong parity
            if bin(mask).count("1") % 2 != charge:
                cls.append([(-e if (mask >> i) & 1 else e) for i, e in enumerate(es)])
    return cls, len(eid), k
print("m   k     n   conflicts(CaDiCaL, median of 3)   time_s", flush=True)
for m in (12, 16, 20, 24, 28, 32, 36, 40, 48, 56, 64, 72, 80, 88, 96):
    cs, ts = [], []
    for s in range(3):
        cls, n, k = tseitin(m, 100 + s)
        t = time.time()
        with Solver(name="cadical153", bootstrap_with=cls) as S:
            S.conf_budget(3_000_000); r = S.solve_limited()
            cs.append(S.accum_stats()["conflicts"]); assert r is not True
        ts.append(time.time() - t)
    print(f"{m:3d} {k:3d} {n:6d}   {int(np.median(cs)):>10d}   {np.median(ts):7.2f}", flush=True)
    if np.median(ts) > 60: break
