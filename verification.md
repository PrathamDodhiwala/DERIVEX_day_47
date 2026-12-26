# Day 47 — Reference verification

The Python reference generator completed using the bundled synthetic inputs. The financial model contains 28 sheets; the interactive Black–Scholes calculator uses spreadsheet formulas, while the other analytical output tables are reference snapshots.

- 1,080 option contracts across 10 representative underlying assets; 35 assets in the master.
- 1,028 implied volatility solutions and 52 flagged observations.
- Maximum absolute put–call parity residual: 8.53e-14.
- Maximum numerical Greek comparison error: approximately 6.16e-6.
- Canonical European call: 11.9053165657; put: 7.5705759639.
- 218 validation cases prepared; application-side execution and reconciliation remain pending.
- 12 stress scenarios and 24 Monte Carlo reference runs generated.

The finite-difference PDE and dynamic hedging modules are implementation contracts, not independently executed solvers. The reference outputs, synthetic dataset and validation cases are for educational development, not live market decisions.
