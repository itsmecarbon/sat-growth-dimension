# How much can the new SAT algorithms save?

**Explicit constants, an exact resolution exponent for d-dimensional formulas, and a √log n barrier under a circuit premise**

Ajay Andrews, Carbon AI Labs. Preprint v6, 25 December 2026.

- This version (v6): doi:[10.5281/zenodo.25614314](https://doi.org/10.5281/zenodo.25614314)
- All versions (always resolves to the latest): doi:[10.5281/zenodo.25014182](https://doi.org/10.5281/zenodo.25014182)
- First version: 9 December 2026, doi:[10.5281/zenodo.25014183](https://doi.org/10.5281/zenodo.25014183)
- alphaXiv: [2612.sat-polynomial-growth-exponent-tight-under-eth](https://www.alphaxiv.org/abs/2612.sat-polynomial-growth-exponent-tight-under-eth)
- Earlier titles: v4–v5 "The factor log n after ETH: tight resolution bounds for SAT in d dimensions"; v1–v3 "SAT on CNF formulas of polynomial growth".

## The results
Call a CNF formula *d-dimensional* if every ball of radius r ≥ 1 in its primal graph holds at most C·r^d variables.

**Proved, no hypothesis**
1. **Upper bound with explicit constant** (Theorem 1). An elementary deterministic algorithm decides every d-dimensional formula in time poly(n)·2^(c·n^(1−1/d)·ln n), with c = 4(2C)^(1/d)/(1 − 2^−(1−1/d)). For d = 2 and C = 5 it beats brute force from n ≈ 3·10^5.
2. **Resolution exponent is exact** (Theorem 3, first published 9 December 2026). Some d-dimensional 3-CNFs need resolution refutations of size 2^Ω(n^(1−1/d) log n), so every CDCL run on them takes that long; every unsatisfiable d-dimensional formula has a refutation of size 2^O(n^(1−1/d) log n). The hard formulas are Tseitin formulas, which Gaussian elimination solves, so this is a statement about resolution, not about SAT on the class.
3. **Thick tubes** (Theorem 6). The same lower bound on formulas with no binary clauses.

**Proved under named premises**

4. **Under (P)**, the running time announced with the October 2026 refutations of ETH: on formulas that are hard for resolution and are not linear systems, such an algorithm saves at least a factor √log n in the exponent (Theorem 4).
5. **Under (P) and new circuit premises (W1/2)**: no algorithm saves more than √log n on that family (Theorem 5).
6. **Under (L)**: no 2^o(tw)·poly(n) algorithm on the class (Proposition 4).

**Measured (illustration, not proof):** solver experiments with CaDiCaL, CryptoMiniSat, Sat4j cutting planes and a blind "un-mixing" test.

The author has not verified the ETH refutations. Results 1–3 do not depend on them.

## How to check them
- **Proofs.** `paper/` holds the PDF and its LaTeX source. Appendix A lists where each proof is and which script reproduces each number.
- **Scripts.** Every instance is generated from a fixed seed. Runs that stopped at a limit are recorded as such.

| Folder / file | What it is |
|---|---|
| `experiment/v6/explicit_constants.py` | Table 1: constants c(d, C) and brute-force crossovers |
| `experiment/v6/tubes_check.py` | Growth constant and treewidth of the tube graphs |
| `experiment/v6/tubes_resolution.py` | CaDiCaL on AND-blinded tube formulas |
| `experiment/v6/tubes_xor.py` | XOR core; CryptoMiniSat with and without Gauss–Jordan |
| `experiment/v6/unmix_test.py`, `unmix_skeleton.py` | Blind un-mixing experiment |
| `experiment/v6/tubes_cp.py` | Sat4j cutting planes against resolution |
| `experiment/cadical_tseitin_v5fix.py` | Theorem 3 check: CaDiCaL on the Tseitin formulas (fit over uncapped sizes, about 2^(0.21m)) |
| `experiment/cms_tseitin.py` | CryptoMiniSat on the same formulas (with Gauss–Jordan every instance is refuted in ≤ 0.31 s) |
| `experiment/original_2026-12-07_*`, `rerun_2026-12-23_output.txt` | The original run of 7 December 2026 and its exact rerun |
| `experiment/cadical_tseitin.py`, `results.csv` | Seven-graph rerun used in v4 (superseded by the v5 fix) |

To rerun:

```
pip install python-sat networkx
python experiment/v6/explicit_constants.py
cd experiment && python cadical_tseitin_v5fix.py
CMS_BIN=/path/to/cryptominisat5 python experiment/v6/tubes_xor.py
JAVA_BIN=java SAT4J_DIR=/path/to/sat4j python experiment/v6/tubes_cp.py
```

The v6 scripts here read tool locations from `CMS_BIN`, `JAVA_BIN` and `SAT4J_DIR`; otherwise they are identical to the copies in the Zenodo record of v6.

**Not checked numerically:** Theorems 4 and 5.

## Corrections and earlier work
If you find an error, or an earlier statement of these results, please open an issue or email ajayandrews@carbonailabs.in. Corrections are credited by name.

## Related work by the author
- BSD and the domino chain: "Reading the Rank", "One Log Unit" and "DPIT and the First Domino" (three preprints, sealed predictions, check reports): [itsmecarbon/dpit-bsd-first-domino](https://github.com/itsmecarbon/dpit-bsd-first-domino)
- DPIT, "Reading a Hidden Dimension from Inside" (the work this note grew out of): doi:[10.5281/zenodo.25013942](https://doi.org/10.5281/zenodo.25013942), [alphaXiv](https://www.alphaxiv.org/abs/2612.reading-a-hidden-dimension-from-inside)
- "P vs NP through DPIT: both sides, connected" (summary): doi:[10.5281/zenodo.25031352](https://doi.org/10.5281/zenodo.25031352)

## AI use
An AI model (Claude, Anthropic) was used in developing the proofs, analysis and drafting, under the author's direction. The author is responsible for the content.

## Licence
- Paper (`paper/`): CC BY 4.0.
- Code (`experiment/`): MIT. See `LICENSE`.
