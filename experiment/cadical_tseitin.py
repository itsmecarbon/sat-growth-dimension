"""Rerun of the CaDiCaL check in the SAT growth-dimension note (v4), 23 Dec 2026.

Instances: Tseitin formulas T(G,c) where G is a random cubic graph X on m vertices with every
edge subdivided by k internal vertices, k = ceil((m / log2(m)^d)^(1/(d-1))) (the paper's scale), d = 2,
and c has odd total charge (charge 1 on vertex 0 only), so T(G,c) is unsatisfiable.
One variable per edge of G. Solver: CaDiCaL 1.5.3 via PySAT, default options.
For each m, SEEDS random cubic graphs (networkx.random_regular_graph(3, m, seed)).
Each run is capped at BUDGET conflicts, as in the original 7 Dec run; capped runs are marked capped=True.
Output: results.csv and summary.json next to this script.
"""
import csv, json, math, statistics, sys, time, platform, hashlib, itertools
from pathlib import Path
import networkx as nx, pysat
from pysat.solvers import Solver

D_DIM, SEEDS, MS, BUDGET = 2, 7, list(range(12, 82, 4)), 3_000_000
HERE = Path(__file__).resolve().parent

def k_of(m, d=D_DIM):
    return max(1, math.ceil((m / math.log2(m) ** d) ** (1 / (d - 1))))

def tseitin(m, seed):
    X = nx.random_regular_graph(3, m, seed=seed)
    k = k_of(m)
    G = nx.Graph()
    nxt = m
    for u, v in X.edges():
        path = [u] + list(range(nxt, nxt + k)) + [v]; nxt += k
        nx.add_path(G, path)
    eid = {frozenset(e): i + 1 for i, e in enumerate(G.edges())}
    clauses = []
    for w in G.nodes():
        vs = [eid[frozenset((w, x))] for x in G.neighbors(w)]
        charge = 1 if w == 0 else 0
        for signs in itertools.product((0, 1), repeat=len(vs)):
            if sum(signs) % 2 != charge:  # forbid assignments with wrong parity
                clauses.append([(-v if s else v) for v, s in zip(vs, signs)])
    return clauses, len(eid), k

def main():
    rows = []
    for m in MS:
        for seed in range(SEEDS):
            cls, n, k = tseitin(m, seed)
            t = time.perf_counter()
            with Solver(name='cadical153', bootstrap_with=cls) as s:
                s.conf_budget(BUDGET); res = s.solve_limited(); st = s.accum_stats()
            rows.append(dict(m=m, seed=seed, k=k, n=n, clauses=len(cls), sat=res, capped=res is None,
                             conflicts=st.get('conflicts'), seconds=round(time.perf_counter() - t, 3)))
            print(rows[-1], flush=True)
    with open(HERE / 'results.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    med = {m: statistics.median(r['conflicts'] for r in rows if r['m'] == m) for m in MS}
    xs = [m for m in MS if med[m] > 0]; ys = [math.log2(med[m]) for m in xs]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    summary = dict(date='2026-12-23', solver='CaDiCaL 1.5.3 (PySAT cadical153)', pysat=pysat.__version__,
                   networkx=nx.__version__, python=sys.version.split()[0], platform=platform.platform(),
                   d=D_DIM, seeds_per_m=SEEDS, none_sat=all(r['sat'] is not True for r in rows), capped_runs=sum(r['capped'] for r in rows), budget=BUDGET,
                   median_conflicts=med, log2_slope_per_core_vertex=round(slope, 4),
                   script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (HERE / 'summary.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))

if __name__ == '__main__':
    main()
