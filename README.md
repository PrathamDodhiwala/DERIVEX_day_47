# DERIVEX — Day 47 / Options Research Studio

[![Watch the demo](media/poster.jpg)](media/demo.mp4)

▶ **[Watch the demo video](media/demo.mp4)**


A local, offline research web app built from the Day 47 financial handoff. Python + NumPy, SciPy, pandas, standard-library HTTP server, HTML/CSS/JavaScript/Canvas. No API keys, Node install or internet required after Python dependency installation.

## Run (Windows)
1. Extract the ZIP completely.
2. Open the extracted DERIVEX directory and double-click **START_DERIVEX.bat**. Python 3.12 or 3.13 recommended.
3. The browser opens automatically at http://127.0.0.1:8050. Keep the console open.
4. If the browser does not open, open that URL yourself. Ctrl+C stops the server.

Alternatively in PowerShell:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```
Use `python app.py --port 8051` with the activated environment when port 8050 is occupied.

## Research views
- Pricing desk: BSM, Black-76 (forward derived from spot), European/American CRR, premium curves, Greeks and strict-bound implied volatility.
- Option chain: searchable 1,080 synthetic contracts; load into pricing desk.
- Numerical lab: CRR convergence, implicit PDE mesh/domain check, seeded plain/antithetic/control-variate Monte Carlo with SE and CI.
- Volatility atlas: supplied synthetic mixture-model surface nodes displayed as heatmap, wireframe, smile and term structure. Missing roots retained; no interpolation or calibration claim.
- Strategy builder: 19 supplied templates, editable legs, exact expiry breakevens/extrema, costs and payoff/P&L.
- Portfolio stress: signed exposures, full repricing versus delta-only, delta-gamma and multi-Greek approximations; custom scenarios.
- Delta hedge: common GBM paths, daily/weekly/monthly rebalancing, cash accrual, approximate dividends and fees.
- Validation register: 218 application-side cases and CSV export; JSON research exports from each view.

## Design
Palette locked: midnight graphite #171D24; brushed steel #29343E; champagne gold #D5B77A; glacier blue #8DB8D8; porcelain silver #E8E6E1. Original desktop research-terminal layout, not a copy of a branded platform. Monospaced financial values, integrated charts and ledger tables; responsive layout.

## Verification
Run `python validate.py` from this folder after dependencies are installed. It writes validation_results.csv (218/218 passed during development). The canonical call is 11.905316565736456; put 7.570575963855. PDE 800-node result is 11.90395817308806; analytic difference approx -0.00136. API calculations tested directly. Browser smoke test script is included optionally (requires Playwright and its Chromium browser, not needed to run the app); full browser rendering could not be verified in the build environment because Chromium is not installed.

## Scope and limitations
The original financial handoff is preserved under finance/ (including XLSX, CSV, documentation and reference scripts). All financial data are synthetic, not real tradable prices. The PDE solver is European implicit Euler only; explicit/CN and American PDE are not included. The surface is reference data, not a calibrated live surface. Exotic options are covered by validation examples, not a dedicated interactive exotic pricer. Hedge dividends are discretized; hedging results depend on assumptions. No live trading, investment recommendation or execution. 
