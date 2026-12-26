An option's price can change even when the underlying price stands still. Understanding why takes more than a payoff chart.

Day 47/60 — DERIVEX: Options Pricing Studio

For today's Finance × Data Science collaboration, I developed the financial and mathematical foundation of a synthetic derivatives research platform.

My finance contribution:
• Black-Scholes-Merton and Black-76 pricing, dividend-adjusted put-call parity and no-arbitrage limits
• CRR binomial pricing and American early exercise
• Delta, Gamma, Vega, Theta, Rho and advanced sensitivities
• Implied volatility recovery, volatility surfaces and multi-leg payoff mathematics
• Portfolio Greek aggregation and hypothetical stress testing

Our reference dataset includes 35 fictional underlying assets, 1,080 synthetic option contracts and 218 validation cases. The canonical ₹100 ATM example produced a call premium of ₹11.9053 and put premium of ₹7.5706; 1,028 implied volatilities were recovered while 52 near-boundary observations were flagged rather than assigned unreliable values.

For a hypothetical +5% spot shock, full portfolio repricing returned −₹3,146.61 versus −₹3,127.00 using delta-gamma approximation. This shows why numerical validation matters in nonlinear risk analysis.

The Data Science implementation will integrate pricing engines, interactive payoffs, numerical solvers and validation. All quotes and scenarios are synthetic, for research and education, never investment performance or live trading.

#60DaysOfProjects #Day47 #QuantitativeFinance #Derivatives #OptionsPricing #BlackScholes #FinancialEngineering #DataScience #RiskManagement #BuildInPublic
