# Calculated findings
- Canonical European call ₹11.9053 and put ₹7.5706 at S=K=100, r=6%, q=1.5%, volatility=25%, T=1 year. Put-call difference ₹4.3347 reflects discounted carry, not free profit.
- 1,080 contracts; maximum parity residual 8.53e-14 INR. All theoretical strike-grid bounds, monotonicity and convexity checks pass. Bid/ask are simulated, not verified market quotes.
- IV: 1028 solved, 52 flagged near bounds; low Vega makes prices insensitive to volatility. Maximum absolute numerical Greek error 6.16e-06 across five derivatives (mixed units). 
- CRR max absolute 500-step European error 0.00486 INR in canonical examples. Check convergence curve rather than assuming monotonic improvement. American premium reflects exercise opportunity.
- Portfolio +5% spot shock: full P&L ₹-3,146.61, delta only ₹-3,520.30, delta-gamma ₹-3,127.00. At +15%, corresponding ₹-7,694.89, ₹-10,560.91, ₹-7,021.22. Local approximation generally improves for small shocks but not guaranteed.
- 250k paths, canonical call: plain MC SE 0.03614; antithetic SE 0.02710; control SE 0.01397. These are actual seeded reference estimates, not market evidence.
- Option risk is nonlinear; portfolio Greek totals can mask asset-specific exposures. Time decay and vol stress create P&L even with fixed spot. Hedging and PDE execution pending. No profit forecast.
