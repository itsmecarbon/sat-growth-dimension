"""Follow-up: give the XOR sense ONLY the recovered parity skeleton (implied clauses, so UNSAT of the skeleton
proves UNSAT of the mixed formula). Separates 'un-mixing failed' from 'solver could not see the parity among the mixed clauses'."""
import sys, os, math, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import unmix_test as u
u.TLIM = 20
rows = []
for kind in ("AND", "MIX2"):
    for t, m in ((1, 64), (1, 96), (2, 12), (2, 20), (3, 8)):
        T = math.log2(m); k = max(2, math.ceil(t * m / T ** 2))
        G = u.tube_graph(m, t, k, 9000 + m + t)
        cls, nv, xcl, ne, gad = u.make_mixed(G, m * 7 + t, kind)
        t0 = time.time(); um, ut, npairs = u.unmix(cls, nv)
        ucls, unv, newx, pairs = um
        X0 = nv  # x-variables are nv+1..nv+len(pairs); renumber to 1..
        sk = [tuple((1 if l > 0 else -1) * (abs(l) - X0) for l in c) for c in newx]
        g = u.run_cms(sk, len(pairs), True); ng = u.run_cms(sk, len(pairs), False)
        r = dict(kind=kind, t=t, m=m, unmix_s=ut, skeleton_clauses=len(sk), skel_gauss=g, skel_nogauss=ng,
                 total_s=round(time.time() - t0, 2))
        rows.append(r); print(r, flush=True)
json.dump(rows, open("unmix_skeleton.json", "w"), indent=1)
