"""Thick-tube family (2026-12-24), candidate for SAT note v6. Light, single thread.

Thin-chain family of Theorems 2/4: cubic expander on m nodes, each edge -> path of length k (one wire).
Thick-tube family: each edge -> strip t wires wide, k long (t x k grid); each node -> t x t junction block.
Equivalent-literal substitution contracts the thin chains but not a strip of width t >= 2.

Checks, d = 2 and d = 3:
 (1) growth: max over sampled centres and radii of |B(v,r)| / r^d stays bounded as m grows (class G(d,C));
 (2) treewidth: min-fill-in heuristic (an upper bound) relative to t*m and to n^(1-1/d) log2 n;
 (3) a lower-bound proxy: an approximately balanced vertex separator must cut whole strips (t vertices each);
     we report t * (edge-expansion cut of the base expander, Kernighan-Lin) as the expected scale.
"""
import math, json, os, random, time
import numpy as np
import networkx as nx
from networkx.algorithms.approximation import treewidth_min_fill_in

random.seed(0)
OUT = os.path.dirname(os.path.abspath(__file__))

def tube_graph(m, t, k, seed):
    H = nx.random_regular_graph(3, m, seed=seed)
    G = nx.Graph()
    # junction: t x t grid block per node, with t "ports" per incident edge side (use one row per port side)
    for v in H.nodes:
        for a in range(t):
            for b in range(t):
                G.add_node(("J", v, a, b))
                if a: G.add_edge(("J", v, a, b), ("J", v, a - 1, b))
                if b: G.add_edge(("J", v, a, b), ("J", v, a, b - 1))
    side = {}  # which boundary row of the junction each incident edge uses
    for v in H.nodes:
        for i, u in enumerate(sorted(H.neighbors(v))):
            side[(v, u)] = i  # 0: row a=0, 1: row a=t-1, 2: column b=0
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
    return G, H

def growth_ratio(G, d, centres=12):
    nodes = list(G.nodes)
    best = 0.0
    for c in random.sample(nodes, min(centres, len(nodes))):
        dist = nx.single_source_shortest_path_length(G, c)
        cnt = np.bincount(np.fromiter(dist.values(), int))
        cum = np.cumsum(cnt)
        r = np.arange(1, len(cum))
        best = max(best, float((cum[1:] / r ** d).max()))
    return best

rows = []
T0 = time.time()
for d in (2, 3):
    for m in (16, 32, 64, 128):
        T = math.log2(m)
        for t in (1, 2, 4):
            k = max(2, math.ceil((t * m / T ** d) ** (1 / (d - 1))))
            G, H = tube_graph(m, t, k, seed=m * 10 + t)
            n = G.number_of_nodes()
            if n > 40000:
                continue
            gr = growth_ratio(G, d)
            tw, _ = treewidth_min_fill_in(G) if n <= 12000 else (None, None)
            A, B = nx.algorithms.community.kernighan_lin_bisection(H, seed=1)
            cut = sum(1 for a, b in H.edges if (a in A) != (b in A))
            scale = n ** (1 - 1 / d) * math.log2(n)
            rows.append(dict(d=d, m=m, t=t, k=k, n=n, growth_max=round(gr, 2), tw_upper=tw,
                             tw_over_tm=(round(tw / (t * m), 3) if tw else None),
                             tw_over_scale=(round(tw / scale, 3) if tw else None),
                             sep_proxy=t * cut, sep_proxy_over_scale=round(t * cut / scale, 3)))
            print(rows[-1], f"{time.time()-T0:.0f}s", flush=True)

json.dump(rows, open(os.path.join(OUT, "tubes_check.json"), "w"), indent=1)
print("done %.0fs" % (time.time() - T0))
