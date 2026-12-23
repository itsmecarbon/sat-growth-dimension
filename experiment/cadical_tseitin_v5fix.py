"""v5 fix of the 23 Dec CaDiCaL rerun (cadical_tseitin.py is kept unchanged).
(A) The paper requires k >= 2 (m >= m0(d), Section 4). The rerun used max(1, .) and so had k = 1 at m = 12, 16.
    Those two sizes are rerun here with k = max(2, .); all other sizes already had k >= 2 and are reused from results.csv.
(B) The slope is fitted only over sizes where no run reached the conflict budget (uncensored), m = 12..72.
    Sizes with capped runs (m = 76, 80) are reported as lower bounds, not fitted."""
import csv, json, math, statistics, hashlib
from pathlib import Path
from pysat.solvers import Solver
import cadical_tseitin as C

HERE = Path(__file__).resolve().parent
C.k_of = lambda m, d=C.D_DIM: max(2, math.ceil((m / math.log2(m) ** d) ** (1 / (d - 1))))
old = [r for r in csv.DictReader(open(HERE / 'results.csv'))]
rows = []
for r in old:
    m = int(r['m'])
    if int(r['k']) >= 2:
        rows.append(dict(m=m, seed=int(r['seed']), k=int(r['k']), n=int(r['n']), capped=r['capped'] == 'True',
                         conflicts=int(r['conflicts']), source='results.csv'))
for m in sorted({int(r['m']) for r in old if int(r['k']) < 2}):
    for seed in range(C.SEEDS):
        cls, n, k = C.tseitin(m, seed)
        with Solver(name='cadical153', bootstrap_with=cls) as s:
            s.conf_budget(C.BUDGET); res = s.solve_limited(); st = s.accum_stats()
        assert res is not True
        rows.append(dict(m=m, seed=seed, k=k, n=n, capped=res is None, conflicts=st['conflicts'], source='rerun k=2'))
rows.sort(key=lambda r: (r['m'], r['seed']))
with open(HERE / 'results_v5fix.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
MS = sorted({r['m'] for r in rows})
med = {m: statistics.median(r['conflicts'] for r in rows if r['m'] == m) for m in MS}
capped = {m: sum(r['capped'] for r in rows if r['m'] == m) for m in MS}
unc = [m for m in MS if capped[m] == 0]
xs, ys = unc, [math.log2(med[m]) for m in unc]
mx, my = statistics.mean(xs), statistics.mean(ys)
slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
# per-run fit as a check (all uncensored runs, not medians)
pr = [(r['m'], math.log2(r['conflicts'])) for r in rows if r['m'] in unc and r['conflicts'] > 0]
px, py = statistics.mean(a for a, _ in pr), statistics.mean(b for _, b in pr)
slope_runs = sum((a - px) * (b - py) for a, b in pr) / sum((a - px) ** 2 for a, _ in pr)
out = dict(k_rule='max(2, ceil((m/log2(m)^d)^(1/(d-1))))', fit_sizes=f'{unc[0]}..{unc[-1]} (no capped runs)',
           log2_slope_medians=round(slope, 4), log2_slope_all_runs=round(slope_runs, 4),
           censored_sizes={m: f'{capped[m]}/{C.SEEDS} capped; median >= {med[m]}' for m in MS if capped[m]},
           median_conflicts=med, none_sat=True,
           script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
(HERE / 'summary_v5fix.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
