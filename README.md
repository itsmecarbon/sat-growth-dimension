# The factor log n after ETH: tight resolution bounds for SAT in d dimensions

Ajay Andrews, Carbon AI Labs. Preprint v5, 23 December 2026.
This version: doi:[10.5281/zenodo.25566176](https://doi.org/10.5281/zenodo.25566176). Previous version (v4): doi:[10.5281/zenodo.25551405](https://doi.org/10.5281/zenodo.25551405). First version: 9 December 2026, doi:[10.5281/zenodo.25014183](https://doi.org/10.5281/zenodo.25014183).

## The results
On CNF formulas of growth dimension d (every ball of radius r in the primal graph holds at most C·r^d variables):

1. **Resolution** (Theorem 3, proved, no complexity assumption, first published 9 December 2026). Refutations cost exactly 2^Θ(n^(1−1/d) log n). The lower bound holds for every CDCL solver; the upper bound holds for CDCL as a proof system. The hard formulas are Tseitin formulas, which Gaussian elimination solves, so this is a statement about resolution.
2. **Against the running time announced with the October 2026 refutations of ETH** (Theorem 4, proved under that running time as an explicit premise). On a family in this class built from random 3-CNFs (not a linear system), every CDCL solver needs 2^Ω(n^(1−1/d) log n), while such an algorithm runs in time 2^O(n^(1−1/d) √log n), asymptotically. The saving lies inside the same factor log n.
3. **Under the Satisfiability Hypothesis** (Corollary 2). There is no 2^O(n^(1−1/d−ε)) algorithm, but at this level the factor log n cannot be seen.

## How to check them
- **Proofs.** Every theorem is proved in full in `paper/`. The PDF and its LaTeX source are both there.
- **Numerical check of Theorem 3.** The scripts in `experiment/` run CaDiCaL on the Tseitin formulas of Theorem 3.

| File | What it is |
|---|---|
| `original_2026-12-07_tseitin.py`, `original_2026-12-07_output.txt` | The original run of 7 December 2026 |
| `rerun_2026-12-23_output.txt` | Exact rerun on 23 December 2026: all 15 rows identical |
| `cadical_tseitin.py`, `results.csv`, `summary.json`, `run.log` | Seven-graph rerun used in v4. It had k = 1 at m = 12, 16 (the paper needs k ≥ 2) and its fit included runs stopped at the conflict limit |
| `cadical_tseitin_v5fix.py`, `results_v5fix.csv`, `summary_v5fix.json` | v5 correction: m = 12, 16 rerun with k = 2; fit only over sizes with no capped run (m = 12..72): about 2^(0.21m). m = 76, 80 are lower bounds |
| `cms_tseitin.py`, `cms_results.csv`, `cms_summary.json`, `cms_run.log` | CryptoMiniSat 5.18.1 on the same formulas, with and without Gauss–Jordan elimination (m up to 1024). With it: every instance refuted in ≤ 0.31 s. Without it: timeouts from m ≈ 80 |

To rerun:

```
pip install python-sat networkx
python experiment/cadical_tseitin.py
python experiment/original_2026-12-07_tseitin.py
python experiment/cadical_tseitin_v5fix.py      # run from experiment/ (imports cadical_tseitin)
CMS_BIN=/path/to/cryptominisat5 python experiment/cms_tseitin.py
```

Each takes minutes on a laptop.

**Not checked numerically:** Theorem 4 and Corollary 2.

## Corrections and earlier work
If you find an error, or an earlier statement of these results, please open an issue or email ajayandrews@carbonailabs.in. Corrections are credited by name.

## AI use
An AI model (Claude, Anthropic) was used in developing the proofs, analysis and drafting, under the author's direction. The author is responsible for the content.

## Licence
- Paper (`paper/`): CC BY 4.0.
- Code (`experiment/`): MIT. See `LICENSE`.
