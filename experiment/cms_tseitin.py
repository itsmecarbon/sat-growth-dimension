"""CryptoMiniSat check on the Theorem 3 formulas of the SAT growth-dimension note (v4), 23 Dec 2026.

Same instances as cadical_tseitin.py (imported unchanged): Tseitin formulas on random cubic graphs with every
edge subdivided at the paper's scale, d = 2, odd total charge (unsatisfiable).
Solver: CryptoMiniSat 5.18.1 binary (P vs NP/tools/cms), two modes as in the sealed W3 run:
  cms_gauss   : --autodisablegauss 0  (Gauss-Jordan on detected XORs forced on)
  cms_nogauss : --xor 0               (XOR detection off; same CDCL core, matched control)
Each run: wall-clock limit TLIM seconds. Runs in parallel (one process per instance).
Output: cms_results.csv and cms_summary.json next to this script.
"""
import csv, json, os, re, shutil, statistics, subprocess, sys, tempfile, time, hashlib, platform
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cadical_tseitin as ct

HERE = Path(__file__).resolve().parent
CMS = Path(os.environ.get("CMS_BIN") or shutil.which("cryptominisat5") or "cryptominisat5")  # path to the CryptoMiniSat 5 binary
SEEDS = 7
MS = list(range(12, 100, 4)) + [128, 192, 256, 384, 512, 1024]
TLIM = 60
MODES = {"cms_gauss": ["--autodisablegauss", "0"], "cms_nogauss": ["--xor", "0"]}


def run(job):
    m, seed, mode, path, n, k, ncl = job
    args = [str(CMS), "--verb", "1", "--maxtime", str(TLIM), *MODES[mode], path]
    t = time.perf_counter()
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=TLIM + 15)
        out, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired:
        out, rc = "", None
    sec = round(time.perf_counter() - t, 3)
    res = {20: "UNSAT", 10: "SAT"}.get(rc, "TIMEOUT")
    cm = re.findall(r"c conflicts\s*:\s*(\d+)", out)
    return dict(m=m, seed=seed, k=k, n=n, clauses=ncl, mode=mode, result=res,
                conflicts=int(cm[-1]) if cm else None, seconds=sec)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="cms_tseitin_"))
    jobs = []
    for m in MS:
        for seed in range(SEEDS):
            cls, n, k = ct.tseitin(m, seed)
            path = tmp / f"t_{m}_{seed}.cnf"
            path.write_text(f"p cnf {n} {len(cls)}\n" + "".join(" ".join(map(str, c)) + " 0\n" for c in cls))
            for mode in MODES:
                jobs.append((m, seed, mode, str(path), n, k, len(cls)))
    workers = max(1, (os.cpu_count() or 2) - 2)
    rows = []
    with ThreadPoolExecutor(workers) as ex:
        for r in ex.map(run, jobs):
            rows.append(r); print(r, flush=True)
    rows.sort(key=lambda r: (r["mode"], r["m"], r["seed"]))
    with open(HERE / "cms_results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    summ = {}
    for mode in MODES:
        summ[mode] = {}
        for m in MS:
            rr = [r for r in rows if r["mode"] == mode and r["m"] == m]
            summ[mode][m] = dict(n_median=statistics.median(r["n"] for r in rr),
                                 unsat=sum(r["result"] == "UNSAT" for r in rr),
                                 sat=sum(r["result"] == "SAT" for r in rr),
                                 timeout=sum(r["result"] == "TIMEOUT" for r in rr),
                                 median_seconds=statistics.median(r["seconds"] for r in rr),
                                 max_seconds=max(r["seconds"] for r in rr),
                                 median_conflicts=statistics.median([r["conflicts"] for r in rr if r["conflicts"] is not None] or [None]))
    out = dict(date="2026-12-23", solver="CryptoMiniSat 5.18.1 binary",
               cms_sha256=hashlib.sha256(CMS.read_bytes()).hexdigest(), d=ct.D_DIM, seeds_per_m=SEEDS,
               time_limit_s=TLIM, parallel_workers=workers, python=sys.version.split()[0],
               platform=platform.platform(), any_sat=any(r["result"] == "SAT" for r in rows),
               by_mode=summ, script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (HERE / "cms_summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
