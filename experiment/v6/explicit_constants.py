"""Explicit constants for Theorem 1 (2026-12-24), via the self-contained proof in SAT_v6_candidates_draft.md, Part 4.

Theorem 1' : every F in G(d,C) with n >= N1 variables is decided in time poly(n) * 2^{c(d,C) n^{1-1/d} ln n},
             c(d,C) = 4 (2C)^{1/d} / (1 - 2^{-(1-1/d)}),
             N1 = least N with (N/2C)^{1/d} >= 2 ln N  (smaller pieces: brute force).
This script prints c, N1 and the crossover n* where c n^{1-1/d} ln n < n (beats brute force 2^n) for several (d, C):
 - C from the constructions: 96*2^d (Theorem 2 family), 288 (tube family, Lemma A);
 - C measured on the constructed instances (sanity checks: max |B|/r^d = 3-5).
"""
import math, json, os

def c_const(d, C):
    return 4 * (2 * C) ** (1 / d) / (1 - 2 ** (-(1 - 1 / d)))

def N1(d, C):
    N = 3
    while (N / (2 * C)) ** (1 / d) < 2 * math.log(N):
        N = int(N * 1.05) + 1
    return N

def crossover(d, C):
    c = c_const(d, C)
    lo, hi = 2.0, 1e300
    f = lambda n: c * n ** (1 - 1 / d) * math.log(n) - n
    # find largest n with f>0 then the crossover after it (f is positive then negative for large n)
    n = 10.0
    while f(n) < 0 and n < 1e12: n *= 1.5          # skip the tiny-n region where f<0 trivially
    while f(n) > 0: n *= 1.5
    lo, hi = n / 1.5, n
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if f(mid) > 0: lo = mid
        else: hi = mid
    return hi

rows = []
# Formula growth constants of the constructions (audit 2026-12-25):
#   thin-chain formulas (Thms low/sep/circ, Prop width): 96*2^d (Lemma growth)
#   Tseitin formulas of Thm res (line graph):            3*96*2^d
#   AND-substituted tube formulas of Thm tubes (d>=2):    2*4*288 = 2304   (the tube GRAPH has 288)
#   C = 5: e.g. any formula whose primal graph is a subgraph of Z^2 (|B(v,r)| <= 2r^2+2r+1 <= 5r^2)
def families(d):
    out = [("thin chains 96*2^d", 96 * 2 ** d), ("Thm res Tseitin 3*96*2^d", 288 * 2 ** d)]
    if d >= 2: out.append(("tube formulas 2304", 2304))
    out.append(("C=5", 5))
    return out
for d in (1.5, 2, 3, 4):
    for label, C in families(d):
        r = dict(d=d, C_label=label, C=C, c=round(c_const(d, C), 1), N1=N1(d, C), crossover_vs_bruteforce=f"{crossover(d, C):.2e}")
        rows.append(r)
        print(r)
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "explicit_constants.json"), "w"), indent=1)
