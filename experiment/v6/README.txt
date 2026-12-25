Scripts and raw outputs for 'How much can the new SAT algorithms save?' (preprint v6, 25 December 2026).
Python 3 with PySAT (CaDiCaL 1.9.5) and networkx; CryptoMiniSat 5 binary for tubes_xor/unmix; Sat4j 2.3.6 + Java for tubes_cp.
Every instance is generated from a fixed seed. Runs that stopped at a limit are recorded as such (result None).
explicit_constants.py  -> Table 1 (constants c(d,C) and crossovers n*)
tubes_check.py         -> growth constant and treewidth of tube graphs
tubes_resolution.py    -> CaDiCaL on AND-blinded tube formulas
tubes_xor.py           -> XOR core and CryptoMiniSat with/without Gauss-Jordan
unmix_test.py, unmix_skeleton.py -> blind un-mixing experiment
tubes_cp.py            -> Sat4j cutting planes vs resolution
The scripts of v5 (Theorem 3 check) are in the v5 record and at github.com/itsmecarbon/sat-growth-dimension.
