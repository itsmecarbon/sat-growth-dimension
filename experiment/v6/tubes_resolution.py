"""Resolution test on thick tubes (2026-12-24). Single process, light.

Formula: AND-substituted Tseitin on the tube graph G(m, t, k) (d = 2 scaling of k).
  Tseitin(G, c): one variable x_e per edge, parity constraint per vertex, odd total charge -> UNSAT.
  AND substitution: x_e := a_e AND b_e (each clause expanded; width <= 8).
Why this family:
  - no two variables are equivalent, so equivalent-literal substitution contracts nothing (unlike thin chains);
  - the parity structure is hidden from plain Gaussian elimination by the AND gadgets;
  - resolution: restricting every b_e := 1 returns Tseitin(G, c); a refutation does not grow under restriction,
    so resolution size >= that for Tseitin(G, c) >= 2^{Omega(tw(G))} (Itsykson-Smirnov, ECCC TR26-332, Thm 1.1).
Measured: CaDiCaL 1.9.5 conflicts vs treewidth (min-fill-in upper bound) for tube widths t = 1, 2, 3.
Question: is the cost per unit treewidth the same for thick tubes as for thin chains?
"""
import math, json, os, random, time, itertools, sys
import networkx as nx
from networkx.algorithms.approximation import treewidth_min_fill_in
from pysat.solvers import Solver

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

def tube_graph(m, t, k, seed):
    H = nx.random_regular_graph(3, m, seed=seed)
    G = nx.Graph()
    for v in H.nodes:
        for a in range(t):
            for b in range(t):
                G.add_node(("J", v, a, b))
                if a: G.add_edge(("J", v, a, b), ("J", v, a - 1, b))
                if b: G.add_edge(("J", v, a, b), ("J", v, a, b - 1))
    side = {}
    for v in H.nodes:
        for i, u in enumerate(sorted(H.neighbors(v))):
            side[(v, u)] = i
    def port(v, u, w):
        s = side[(v, u)]
        if s == 0: return ("J", v, 0, w)
        if s == 1: return ("J", v, t - 1, w)
        return ("J", v, w, 0)
    for (u, v) in H.edges:
        for w in range(t):
            prev = port(u, v, w)
            for i in range(k):
                node = ("T", min(u, v), max(u, v), w, i)
                G.add_edge(prev, node)
                if w: G.add_edge(node, ("T", min(u, v), max(u, v), w - 1, i))
                prev = node
            G.add_edge(prev, port(v, u, w))
    return G

def and_tseitin(G, seed):
    rng = random.Random(seed)
    edges = list(G.edges)
    eid = {frozenset(e): i for i, e in enumerate(edges)}
    A = lambda i: 2 * i + 1
    B = lambda i: 2 * i + 2
    nodes = list(G.nodes)
    charge = {v: rng.randint(0, 1) for v in nodes}
    if sum(charge.values()) % 2 == 0:
        charge[nodes[0]] ^= 1
    clauses = []
    for v in nodes:
        inc = [eid[frozenset((v, u))] for u in G.neighbors(v)]
        q = len(inc)
        for signs in itertools.product((0, 1), repeat=q):
            # forbid assignments x = signs whose parity != charge
            if sum(signs) % 2 == charge[v]:
                continue
            # clause: OR_j (x_j != signs_j); x_j = a_j & b_j
            parts = []
            for j, s in enumerate(signs):
                i = inc[j]
                if s == 1:          # literal NOT x = (-a or -b): one alternative with two literals
                    parts.append([[-A(i), -B(i)]])
                else:               # literal x = a & b: two alternatives (a) and (b) -> distribute
                    parts.append([[A(i)], [B(i)]])
            for combo in itertools.product(*parts):
                clauses.append([lit for alt in combo for lit in alt])
    return clauses, 2 * len(edges)

def run(m, t, seed, budget=20_000_000):
    T = math.log2(m)
    k = max(2, math.ceil(t * m / T ** 2))      # d = 2 scaling
    G = tube_graph(m, t, k, seed)
    tw, _ = treewidth_min_fill_in(G)
    cls, nv = and_tseitin(G, seed)
    t0 = time.time()
    with Solver(name="cadical195", bootstrap_with=cls) as s:
        s.conf_budget(budget)
        res = s.solve_limited()
        st = s.accum_stats()
    return dict(m=m, t=t, k=k, nodes=G.number_of_nodes(), vars=nv, clauses=len(cls), tw=tw,
                result=res, conflicts=st.get("conflicts"), seconds=round(time.time() - t0, 2))

if __name__ == "__main__":
    plan = {1: [8, 12, 16, 20, 24, 28, 32, 36, 40, 48],
            2: [4, 6, 8, 10, 12, 14, 16, 18, 20],
            3: [4, 6, 8, 10, 12, 14]}
    rows = []
    T0 = time.time()
    for t, ms in plan.items():
        for m in ms:
            for seed in (1, 2):
                r = run(m, t, seed * 1000 + m)
                rows.append(r)
                print(r, f"total {time.time()-T0:.0f}s", flush=True)
                if r["result"] is None or r["seconds"] > 120:
                    break
            if rows[-1]["result"] is None or rows[-1]["seconds"] > 120:
                break
    json.dump(rows, open(os.path.join(HERE, "tubes_resolution.json"), "w"), indent=1)
    print("done %.0fs" % (time.time() - T0))
