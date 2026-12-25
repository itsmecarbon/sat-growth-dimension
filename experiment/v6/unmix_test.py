"""Un-mixing test (2026-12-24). User's idea: mixing (entropy added) can be reversed mathematically; combine the
reversal with the sense that the mixing blinded.

Mixed formulas: Tseitin(G) on tube graphs, each parity variable x_e hidden behind a 2-input gadget x_e = g_e(a_e, b_e):
  'AND'  : every g_e = AND
  'MIX2' : g_e drawn at random from the 8 AND/OR-type gates (AND, OR with any input negations)
  'MIX3' : g_e = a random balanced 3-input function f_e(a_e, b_e, c_e)  (outside the un-mixer's 2-input library)
Un-mixer (blind: sees only the CNF):
  1. for each variable a, candidate partners = variables co-occurring with a, ranked by co-occurrence;
  2. accept (a, b, g) if, for some gate g in the 2-input library, mapping every clause's {a,b}-part back to x or -x
     and re-expanding reproduces EXACTLY the clauses that contain a or b (local exact-reversal check);
  3. if every variable is paired, rebuild the x-clauses (dedupe) and add definitions x <-> g(a,b).
     The x-clauses are implied by F plus the definitions, so the result is equisatisfiable.
Then the XOR sense: CryptoMiniSat with Gauss on the un-mixed formula, against the raw mixed formula.
"""
import os, sys, json, time, math, random, itertools, subprocess, tempfile
from collections import defaultdict
import networkx as nx

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tubes_resolution import tube_graph
from tubes_xor import tseitin, xor_core

import shutil
CMS = os.environ.get("CMS_BIN") or shutil.which("cryptominisat5") or "cryptominisat5"  # CryptoMiniSat 5 binary
TLIM = 40

# 2-input gate library: gate = (sa, sb, kind): kind 'and' -> (la AND lb), 'or' -> (la OR lb), la = a if sa else -a
LIB = [(sa, sb, kind) for kind in ("and", "or") for sa in (1, -1) for sb in (1, -1)]

def cnf_of(lit_pos, a, b, gate):
    """CNF (list of tuples) over {a,b} for the literal x (lit_pos=True) or -x, where x = gate(a,b)."""
    sa, sb, kind = gate
    la, lb = sa * a, sb * b
    if kind == "and":
        out = [(la,), (lb,)] if lit_pos else [(-la, -lb)]
    else:
        out = [(la, lb)] if lit_pos else [(-la,), (-lb,)]
    return [tuple(sorted(c)) for c in out]

def expand(xclauses, gadgets):
    """xclauses over x-vars (index e+1); gadgets[e] = ('2', a, b, gate) or ('3', a, b, c, f)."""
    out = []
    for C in xclauses:
        parts = []
        for lit in C:
            e = abs(lit) - 1
            gd = gadgets[e]
            if gd[0] == "2":
                parts.append(cnf_of(lit > 0, gd[1], gd[2], gd[3]))
            else:
                _, a, b, cc, f = gd
                want = 1 if lit > 0 else 0
                cl = []
                for bits in itertools.product((0, 1), repeat=3):
                    if f[bits] != want:   # forbid this assignment
                        cl.append(tuple((-v if bit else v) for v, bit in zip((a, b, cc), bits)))
                parts.append(cl)
        for combo in itertools.product(*parts):
            out.append(tuple(sorted(set(l for p in combo for l in p))))
    return out

def make_mixed(G, seed, kind):
    rng = random.Random(seed)
    xcl, ne = tseitin(G, seed)
    gadgets, nv = [], 0
    for e in range(ne):
        if kind == "MIX3":
            a, b, cc = nv + 1, nv + 2, nv + 3; nv += 3
            while True:
                vals = [rng.randint(0, 1) for _ in range(8)]
                if sum(vals) == 4: break
            f = dict(zip(itertools.product((0, 1), repeat=3), vals))
            gadgets.append(("3", a, b, cc, f))
        else:
            a, b = nv + 1, nv + 2; nv += 2
            g = ("and" and (1, 1, "and")) if kind == "AND" else rng.choice(LIB)
            gadgets.append(("2", a, b, g))
    cls = list(set(expand(xcl, gadgets)))
    rng.shuffle(cls)
    return cls, nv, xcl, ne, gadgets

def unmix(cls, nv):
    t0 = time.time()
    occ = defaultdict(set)
    for i, C in enumerate(cls):
        for l in C:
            occ[abs(l)].add(i)
    clset = set(cls)
    paired, pairs = set(), []
    for a in range(1, nv + 1):
        if a in paired: continue
        co = defaultdict(int)
        for i in occ[a]:
            for l in cls[i]:
                if abs(l) != a and abs(l) not in paired: co[abs(l)] += 1
        ok = None
        for b, _ in sorted(co.items(), key=lambda z: -z[1])[:8]:
            local = [cls[i] for i in occ[a] | occ[b]]
            for g in LIB:
                pos, neg = set(cnf_of(True, a, b, g)), set(cnf_of(False, a, b, g))
                # map each local clause: its {a,b}-part must be one CNF clause of x or of -x
                mapped = set(); good = True
                for C in local:
                    part = tuple(sorted(l for l in C if abs(l) in (a, b)))
                    rest = tuple(l for l in C if abs(l) not in (a, b))
                    if part in pos: mapped.add((rest, 1))
                    elif part in neg: mapped.add((rest, -1))
                    else: good = False; break
                if not good: continue
                # exact reversal check: re-expanding the mapped clauses gives exactly the local clauses
                re = set()
                for rest, s in mapped:
                    for piece in (cnf_of(s > 0, a, b, g)):
                        re.add(tuple(sorted(rest + piece)))
                if re == set(tuple(sorted(C)) for C in local):
                    ok = (b, g); break
            if ok: break
        if not ok:
            return None, round(time.time() - t0, 2), len(pairs)
        paired |= {a, ok[0]}
        pairs.append((a, ok[0], ok[1]))
    # rebuild x-clauses: x-variable index per pair
    xid = {}
    for j, (a, b, g) in enumerate(pairs):
        xid[a] = xid[b] = (nv + j + 1, a, b, g)
    newx = set()
    for C in cls:
        lits, seen, okc = [], set(), True
        for l in C:
            X, a, b, g = xid[abs(l)]
            if X in seen: continue
            part = tuple(sorted(m for m in C if abs(m) in (a, b)))
            if part in set(cnf_of(True, a, b, g)): lits.append(X)
            elif part in set(cnf_of(False, a, b, g)): lits.append(-X)
            else: okc = False; break
            seen.add(X)
        if okc: newx.add(tuple(sorted(lits)))
    defs = []
    for (a, b, g) in pairs:
        X = xid[a][0]
        for piece in cnf_of(True, a, b, g):      # x -> g : (-x or piece_clause)
            defs.append((-X,) + piece)
        for piece in cnf_of(False, a, b, g):     # -x -> -g : (x or piece_clause)
            defs.append((X,) + piece)
    out = list(cls) + defs + [tuple(c) for c in newx]
    return (out, nv + len(pairs), newx, pairs), round(time.time() - t0, 2), len(pairs)

def run_cms(cls, nv, gauss=True):
    with tempfile.NamedTemporaryFile("w", suffix=".cnf", delete=False) as fh:
        fh.write(f"p cnf {nv} {len(cls)}\n")
        for c in cls: fh.write(" ".join(map(str, c)) + " 0\n")
        path = fh.name
    args = [CMS, "--verb", "0", f"--maxtime={TLIM}"] + (["--autodisablegauss", "0"] if gauss else ["--xor", "0"])
    t = time.time()
    try:
        out = subprocess.run(args + [path], capture_output=True, text=True, timeout=TLIM + 30).stdout
        res = "UNSAT" if "UNSATISFIABLE" in out else ("SAT" if "s SATISFIABLE" in out else None)
    except subprocess.TimeoutExpired:
        res = None
    os.unlink(path)
    return res, round(time.time() - t, 2)

if __name__ == "__main__":
    rows = []
    T0 = time.time()
    for kind in ("AND", "MIX2", "MIX3"):
        for t, m in ((1, 64), (1, 96), (2, 12), (2, 20), (3, 8)):
            T = math.log2(m)
            k = max(2, math.ceil(t * m / T ** 2))
            G = tube_graph(m, t, k, 9000 + m + t)
            cls, nv, xcl, ne, gadgets = make_mixed(G, m * 7 + t, kind)
            raw = run_cms(cls, nv, True)
            um, ut, npairs = unmix(cls, nv)
            r = dict(kind=kind, t=t, m=m, k=k, vars=nv, clauses=len(cls), raw_gauss=raw, unmix_seconds=ut,
                     pairs_found=npairs, gadgets=ne, unmixed=um is not None, xor_core_frac=round(xor_core(G) / ne, 3))
            if um is not None:
                ucls, unv, newx, pairs = um
                # exact check: rebuilt parity clauses == original Tseitin clauses (x of pair j <-> edge of its a-variable)
                xmap = {nv + j + 1: (min(a, b) - 1) // 2 + 1 for j, (a, b, g) in enumerate(pairs)}
                rebuilt = set(tuple(sorted((1 if l > 0 else -1) * xmap[abs(l)] for l in c)) for c in newx)
                orig = set(tuple(sorted(c)) for c in xcl)
                r["rebuilt_x_clauses"] = len(newx)
                r["rebuilt_equals_original"] = rebuilt == orig
                r["pairs_correct"] = all((min(a, b) - 1) // 2 == (max(a, b) - 1) // 2 and abs(a - b) == 1 for a, b, g in pairs)
                r["unmixed_gauss"] = run_cms(ucls, unv, True)
                r["unmixed_nogauss"] = run_cms(ucls, unv, False)
            rows.append(r)
            print(r, f"total {time.time()-T0:.0f}s", flush=True)
    json.dump(rows, open(os.path.join(HERE, "unmix_results.json"), "w"), indent=1, default=str)
    print("done %.0fs" % (time.time() - T0))
