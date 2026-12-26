import numpy as np,pandas as pd, math, json,time
from scipy.special import ndtr
from scipy.optimize import brentq
from scipy.integrate import quad
from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent)
N=ndtr; phi=lambda x: np.exp(-x*x/2)/np.sqrt(2*np.pi)
def price(S,K,r,q,v,T,typ):
    if S<=0 or K<=0 or v<0 or T<0: raise ValueError('INVALID_INPUT')
    sign=1 if typ=='call' else -1
    if T==0:return max(sign*(S-K),0)
    a=S*np.exp(-q*T);b=K*np.exp(-r*T)
    if v==0:return max(sign*(a-b),0)
    d=(np.log(S/K)+(r-q+v*v/2)*T)/(v*np.sqrt(T));e=d-v*np.sqrt(T)
    return float(sign*(a*N(sign*d)-b*N(sign*e)))
def greeks(S,K,r,q,v,T,typ):
    if T<=0 or v<=0:return [np.nan]*9
    d=(np.log(S/K)+(r-q+v*v/2)*T)/(v*np.sqrt(T));e=d-v*np.sqrt(T);s=1 if typ=='call' else -1
    a=np.exp(-q*T);b=np.exp(-r*T)
    delta=s*a*N(s*d); gamma=a*phi(d)/(S*v*np.sqrt(T));vega=S*a*phi(d)*np.sqrt(T)
    theta=-S*a*phi(d)*v/(2*np.sqrt(T))-s*r*K*b*N(s*e)+s*q*S*a*N(s*d)
    rho=s*K*T*b*N(s*e); dividend=-s*S*T*a*N(s*d)
    vanna=-a*phi(d)*e/v; vomma=vega*d*e/v
    ddT=((r-q+v*v/2)*T-np.log(S/K))/(2*v*T**1.5)
    charm=q*delta-a*phi(d)*ddT
    return [delta,gamma,vega,theta,rho,dividend,vanna,vomma,charm]
gn=['delta','gamma','vega_unit','theta_year','rho_unit','dividend_sensitivity','vanna','vomma','charm_year']
def iv(S,K,r,q,T,p,typ):
    if T<=0:return None,'EXPIRY'
    s=1 if typ=='call' else -1;a=S*np.exp(-q*T);b=K*np.exp(-r*T);lo=max(s*(a-b),0);hi=a if s==1 else b
    if p<lo-1e-10 or p>=hi:return None,'INVALID_PREMIUM'
    if p<=lo+1e-10:return None,'LOW_VEGA_OR_ZERO'
    if price(S,K,r,q,5,T,typ)<p:return None,'OUTSIDE_BRACKET'
    return brentq(lambda v:price(S,K,r,q,v,T,typ)-p,0,5,xtol=1e-12),'SOLVED'
def tree(S,K,r,q,v,T,typ,n,american=False):
    s=1 if typ=='call' else -1
    if T==0:return max(s*(S-K),0),None,None,None,[]
    if v==0:
        times=np.linspace(0,T,n+1);vals=np.exp(-r*times)*np.maximum(s*(S*np.exp((r-q)*times)-K),0)
        return float(max(vals) if american else vals[-1]),None,None,None,[]
    dt=T/n;u=np.exp(v*np.sqrt(dt));d=1/u;p=(np.exp((r-q)*dt)-d)/(u-d)
    if not 0<=p<=1:return None,u,d,p,[]
    j=np.arange(n+1);val=np.maximum(s*(S*u**j*d**(n-j)-K),0);bound=[]
    for i in range(n-1,-1,-1):
        val=np.exp(-r*dt)*(p*val[1:]+(1-p)*val[:-1])
        if american:
            j=np.arange(i+1);spot=S*u**j*d**(i-j);ex=np.maximum(s*(spot-K),0);mask=(ex>val+1e-10)&(ex>0)
            if mask.any():bound.append((i,i*dt,float(spot[mask].min() if s==1 else spot[mask].max())))
            val=np.maximum(val,ex)
    return float(val[0]),u,d,p,bound
def save(n,x):pd.DataFrame(x).to_csv(n+'.csv',index=False)
u=pd.read_csv('source_investment_universe.csv');h=pd.read_csv('source_market_data.csv');st=pd.read_csv('source_return_statistics.csv');ew=pd.read_csv('source_ewma.csv')
last=h.sort_values('trading_date').groupby('asset_id').tail(1);e=ew[np.isclose(ew.decay,.94)].sort_values('trading_date').groupby('asset_id').tail(1)
u=u[u.asset_id.str.startswith('ALP')].merge(last[['asset_id','trading_date','closing_price','risk_free_annual']],on='asset_id').merge(st[['asset_id','annual_volatility','annual_arithmetic']],on='asset_id').merge(e[['asset_id','annual_volatility']],on='asset_id',suffixes=('_historical','_ewma'))
a=pd.DataFrame({'asset_id':u.asset_id,'asset_name':u.asset_name,'sector':u.sector,'valuation_date':u.trading_date,'spot_price':u.closing_price,'historical_volatility':u.annual_volatility_historical,'ewma_volatility':u.annual_volatility_ewma,'selected_volatility':u.annual_volatility_ewma,'risk_free_rate':u.risk_free_annual,'dividend_yield':.015,'historical_return_annual_arithmetic':u.annual_arithmetic,'source_classification':'ALPHA synthetic; VOLATIS EWMA 0.94; hypothetical dividend'})
assert len(a)==35 and a.selected_volatility.notna().all()
save('underlying_asset_master',a)
subset=a.groupby('sector',sort=False).head(2).head(10); rows=[]
for A in subset.itertuples():
 for days in [7,30,60,90,180,365]:
  T=days/365;S=A.spot_price;r=A.risk_free_rate;q=A.dividend_yield;v=A.selected_volatility
  for m in [.70,.80,.90,.95,1,1.05,1.10,1.20,1.30]:
   K=S*m
   for typ in ['call','put']:
    p=price(S,K,r,q,v,T,typ);s=1 if typ=='call' else -1;intr=max(s*(S-K),0);lo=max(s*(S*np.exp(-q*T)-K*np.exp(-r*T)),0);hi=S*np.exp(-q*T) if s==1 else K*np.exp(-r*T);spread=max(.0001,p*.01)
    rows.append(dict(contract_id=f'{A.asset_id}-{days}-{m:.2f}-{typ[0].upper()}',asset_id=A.asset_id,valuation_date=A.valuation_date,expiration_date=str(pd.Timestamp(A.valuation_date)+pd.Timedelta(days=days))[:10],days=days,T=T,option_type=typ,exercise_style='European',K=K,S=S,r=r,q=q,sigma=v,multiplier=100,premium=p,intrinsic=intr,time_value=p-intr,moneyness='ATM' if m==1 else ('ITM' if intr>0 else 'OTM'),bid=max(lo,p-spread),ask=min(hi,p+spread),quote_source='simulated model quote; not executable'))
chain=pd.DataFrame(rows);save('synthetic_option_chain',chain)
def inputs(x):return [x.S,x.K,x.r,x.q,x.sigma,x.T,x.option_type]
bs=[];b76=[];gs=[];ng=[];ivs=[]
for x in chain.itertuples():
 S,K,r,q,v,T,t=inputs(x);d1=(np.log(S/K)+(r-q+v*v/2)*T)/(v*np.sqrt(T));d2=d1-v*np.sqrt(T);F=S*np.exp((r-q)*T);g=greeks(*inputs(x)); sign=1 if t=='call' else -1
 bs.append(dict(contract_id=x.contract_id,S=S,K=K,r=r,q=q,sigma=v,T=T,option_type=t,d1=d1,d2=d2,price=x.premium))
 b76.append(dict(contract_id=x.contract_id,F=F,K=K,r=r,sigma=v,T=T,option_type=t,price=float(np.exp(-r*T)*sign*(F*N(sign*d1)-K*N(sign*d2))),forward_delta=sign*np.exp(-r*T)*N(sign*d1)))
 gs.append(dict(contract_id=x.contract_id,**dict(zip(gn,g)),vega_1pp=g[2]/100,theta_day=g[3]/365,rho_1pp=g[4]/100))
 hs=S*1e-4;hv=1e-5;ht=min(T/10,1e-5);hr=1e-5
 f=lambda S=S,K=K,r=r,q=q,v=v,T=T:price(S,K,r,q,v,T,t)
 pp=f(S=S+hs);pm=f(S=S-hs);num=[(pp-pm)/(2*hs),(pp-2*x.premium+pm)/hs**2,(f(v=v+hv)-f(v=v-hv))/(2*hv),(f(T=T-ht)-f(T=T+ht))/(2*ht),(f(r=r+hr)-f(r=r-hr))/(2*hr)]
 ng.append(dict(contract_id=x.contract_id,**{k:y for k,y in zip(gn[:5],num)},max_abs_error=max(abs(np.array(num)-g[:5]))))
 z,status=iv(S,K,r,q,T,x.premium,t);ivs.append(dict(contract_id=x.contract_id,premium=x.premium,known_vol=v,recovered_vol=z,status=status,error=None if z is None else z-v))
for n,d in [('expected_black_scholes_results',bs),('expected_black76_results',b76),('expected_option_greeks',gs),('expected_numerical_greeks',ng),('implied_volatility_inputs',chain[['contract_id','S','K','r','q','T','option_type','premium']]),('expected_implied_volatility',ivs)]:save(n,d)
par=[];arb=[]
for (aid,days),g in chain.groupby(['asset_id','days']):
 c=g[g.option_type=='call'].sort_values('K');p=g[g.option_type=='put'].sort_values('K')
 for x,y in zip(c.itertuples(),p.itertuples()):
  S,K,r,q,v,T,t=inputs(x);lhs=x.premium-y.premium;rhs=S*np.exp(-q*T)-K*np.exp(-r*T)
  par.append(dict(asset_id=aid,days=days,K=K,call=x.premium,put=y.premium,parity_rhs=rhs,residual=lhs-rhs))
 for typ,gg in [('call',c),('put',p)]:
  k=gg.K.to_numpy();pr=gg.premium.to_numpy();s=1 if typ=='call' else -1;A=gg.S.iloc[0]*np.exp(-gg.q.iloc[0]*gg['T'].iloc[0]);B=k*np.exp(-gg.r.iloc[0]*gg['T'].iloc[0]);low=np.maximum(s*(A-B),0);high=A if s==1 else B;sl=np.diff(pr)/np.diff(k)
  arb.append(dict(asset_id=aid,days=days,option_type=typ,min_lower_margin=np.min(pr-low),min_upper_margin=np.min(high-pr),monotonic=bool(np.all(s*sl<=1e-10)),convex=bool(np.all(np.diff(sl)>=-1e-10)),bounds=bool(np.all(pr>=low-1e-10)&np.all(pr<=high+1e-10))))
save('expected_put_call_parity',par);save('expected_no_arbitrage_checks',arb)
# canonical worked examples
params=[];bins=[];ams=[];bounds=[]
for S,K,r,q,v,T in [(100,100,.06,.015,.25,1),(100,110,.06,0,.25,.5),(100,90,.06,.05,.25,1),(100,100,-.02,0,.2,1)]:
 for t in ['call','put']:
  for n in [1,2,5,10,25,50,100,250,500]:
   id=f'B{len(params)+1:03}';eur,U,D,P,_=tree(S,K,r,q,v,T,t,n);am,_,_,_,bd=tree(S,K,r,q,v,T,t,n,True);ref=price(S,K,r,q,v,T,t);params.append(dict(id=id,S=S,K=K,r=r,q=q,sigma=v,T=T,option_type=t,steps=n,u=U,d=D,p=P))
   bins.append(dict(id=id,steps=n,european=eur,BSM=ref,error=None if eur is None else eur-ref,status='INVALID_PROBABILITY' if eur is None else 'SOLVED'));ams.append(dict(id=id,american=am,european=eur,early_exercise_premium=None if am is None else am-eur))
   if n in [50,500]:
    for i,tt,spot in bd:bounds.append(dict(id=id,steps=n,node_time=tt,step=i,exercise_boundary=spot))
for n,d in [('binomial_tree_parameters',params),('expected_binomial_prices',bins),('expected_american_option_prices',ams),('expected_exercise_boundaries',bounds)]:save(n,d)
# MC executed with independent pairs for antithetic SE
mc=[];mcp=[]
S=K=100;r=.06;q=.015;v=.25;T=1
for paths in [10000,50000,100000,250000]:
 for typ in ['call','put']:
  for method in ['plain','antithetic','control']:
   start=time.perf_counter();seed=4700+paths; rng=np.random.default_rng(seed);z=rng.standard_normal(paths//2 if method=='antithetic' else paths);s=1 if typ=='call' else -1
   st=lambda z:S*np.exp((r-q-v*v/2)*T+v*np.sqrt(T)*z);pay=lambda z:np.exp(-r*T)*np.maximum(s*(st(z)-K),0)
   y=pay(z)
   if method=='antithetic':y=(y+pay(-z))/2
   if method=='control':
    ctrl=st(z)*np.exp(-r*T);beta=np.cov(y,ctrl,ddof=1)[0,1]/np.var(ctrl,ddof=1);y=y-beta*(ctrl-S*np.exp(-q*T))
   p=y.mean();se=y.std(ddof=1)/np.sqrt(len(y));ref=price(S,K,r,q,v,T,typ)
   mcp.append(dict(paths=paths,seed=seed,method=method,option_type=typ,S=S,K=K,r=r,q=q,sigma=v,T=T))
   mc.append(dict(paths=paths,seed=seed,method=method,option_type=typ,estimate=p,se=se,ci_low=p-1.96*se,ci_high=p+1.96*se,BSM=ref,error=p-ref,runtime_seconds=time.perf_counter()-start))
save('monte_carlo_parameters',mcp);save('monte_carlo_reference_results',mc)
# mixture of fixed GBM vols, arbitrage consistent at common forward moneyness
surf=[];sa=[]
for A in subset.head(3).itertuples():
 S=A.spot_price;r=A.risk_free_rate;q=A.dividend_yield;v=A.selected_volatility
 sa.append(dict(asset_id=A.asset_id,low_vol=v*.65,high_vol=v*1.35,low_weight=.5,high_weight=.5,method='constant risk-neutral mixture'))
 for days in [7,30,60,90,180,365]:
  T=days/365;F=S*np.exp((r-q)*T)
  for m in np.linspace(.7,1.3,13):
   K=F*m;pr=.5*price(S,K,r,q,v*.65,T,'call')+.5*price(S,K,r,q,v*1.35,T,'call');z,status=iv(S,K,r,q,T,pr,'call')
   surf.append(dict(asset_id=A.asset_id,days=days,T=T,F=F,K=K,forward_moneyness=m,log_moneyness=np.log(m),call_price=pr,implied_vol=z,total_variance=None if z is None else z*z*T,status=status,normalized_call=pr/(S*np.exp(-q*T))))
save('volatility_surface_assumptions',sa);save('expected_volatility_surface',surf)
# payoff strategies and exact piecewise extrema on nonnegative underlying
strategies={
'covered call':[('stock',0,1),('call',110,-1)],'protective put':[('stock',0,1),('put',90,1)],'bull call spread':[('call',90,1),('call',110,-1)],'bear put spread':[('put',110,1),('put',90,-1)],'bull put spread':[('put',110,-1),('put',90,1)],'bear call spread':[('call',90,-1),('call',110,1)],'long straddle':[('call',100,1),('put',100,1)],'short straddle':[('call',100,-1),('put',100,-1)],'long strangle':[('call',110,1),('put',90,1)],'short strangle':[('call',110,-1),('put',90,-1)],'butterfly':[('call',90,1),('call',100,-2),('call',110,1)],'iron condor':[('put',80,1),('put',90,-1),('call',110,-1),('call',120,1)],'collar':[('stock',0,1),('put',90,1),('call',110,-1)]}
for t in ['call','put','stock']:
 for s in [1,-1]:strategies[f'{"long" if s==1 else "short"} {t}']=[(t,100 if t!='stock' else 0,s)]
S=100;r=.06;q=.015;v=.25;defs=[];payoffs=[];metrics=[]
for name,legs in strategies.items():
 net=0;cost=0;g=np.zeros(9);mult=100;T=.5
 for t,K,s in legs:
  pr=S if t=='stock' else price(S,K,r,q,v,T,t);net+=s*pr*mult;cost+=abs(s)*mult*.02;g+=s*mult*(np.array([1,0,0,0,0,0,0,0,0]) if t=='stock' else np.array(greeks(S,K,r,q,v,T,t)))
  defs.append(dict(strategy=name,option_type=t,K=K,quantity=s,multiplier=mult,premium=pr,T=T,transaction_cost_per_unit=.02))
 def payoff(x):return sum(s*mult*(x if t=='stock' else max((1 if t=='call' else -1)*(x-K),0)) for t,K,s in legs)
 def pnl(x):return payoff(x)-net-cost
 knots=sorted(set([0]+[K for t,K,s in legs if t!='stock']+[200])); ys=[pnl(x) for x in knots];slope=sum(s*mult for t,K,s in legs if t in ['stock','call']);roots=[]
 for x,y,p1,p2 in zip(knots[:-1],knots[1:],ys[:-1],ys[1:]):
  if p1*p2<0:roots.append(x-p1*(y-x)/(p2-p1))
  elif abs(p1)<1e-9:roots.append(x)
 if slope and -ys[-1]/slope>0:roots.append(knots[-1]-ys[-1]/slope)
 metrics.append(dict(strategy=name,net_initial_debit=net,transaction_cost=cost,max_profit='unbounded' if slope>0 else max(ys),max_loss='unbounded' if slope<0 else max(0,-min(ys)),breakevens=';'.join(f'{x:.8f}' for x in roots),**dict(zip(gn,g))))
 for x in np.linspace(0,200,101):payoffs.append(dict(strategy=name,terminal_spot=x,payoff=payoff(x),profit=pnl(x)))
for n,d in [('option_strategy_definitions',defs),('expected_option_payoffs',payoffs),('expected_strategy_metrics',metrics)]:save(n,d)
# portfolio and risk
pc=chain[(chain.days.isin([90,180])) & (np.isclose(chain.K/chain.S,1))].iloc[::3].copy();pc['quantity']=[(-1 if i%3==0 else 1)*(i%4+1) for i in range(len(pc))]
pg=[]
for x in pc.itertuples():
 g=np.array(greeks(*inputs(x)));fac=x.quantity*x.multiplier;pg.append(dict(contract_id=x.contract_id,asset_id=x.asset_id,sector=a.set_index('asset_id').loc[x.asset_id,'sector'],quantity=x.quantity,market_value=x.premium*fac,gross_value=abs(x.premium*fac),delta_equivalent=x.S*g[0]*fac,**dict(zip(gn,g*fac))))
save('derivatives_portfolio',pc);save('expected_portfolio_greeks',pg)
pd.DataFrame(pg).groupby('sector').sum(numeric_only=True).to_csv('portfolio_sector_greeks.csv')
sc=[('base',0,0,0,0),('spot+5%',.05,0,0,0),('spot-5%',-.05,0,0,0),('spot+15%',.15,0,0,0),('spot-15%',-.15,0,0,0),('vol+10pp',0,.1,0,0),('vol-5pp',0,-.05,0,0),('rate+2pp',0,0,.02,0),('rate-2pp',0,0,-.02,0),('time decay',0,0,0,30),('bearish',-.15,.15,.01,7),('bullish',.15,-.05,-.01,7)]
save('stress_scenario_assumptions',[dict(scenario=n,spot_shock=s,vol_change=v,rate_change=r,elapsed_days=d) for n,s,v,r,d in sc])
stress=[]
for name,sp,vs,rs,days in sc:
 for x in pc.itertuples():
  S,K,r,q,v,T,t=inputs(x);g=greeks(*inputs(x));fac=x.quantity*x.multiplier;ds=S*sp;dv=max(0,v+vs)-v;dt=min(T,days/365);newp=price(S+ds,K,r+rs,q,v+dv,T-dt,t);z=greeks(S+ds,K,r+rs,q,v+dv,T-dt,t);full=(newp-x.premium)*fac;d1=g[0]*ds*fac;d2=d1+.5*g[1]*ds**2*fac;multi=d2+(g[2]*dv+g[3]*dt+g[4]*rs)*fac
  stress.append(dict(scenario=name,contract_id=x.contract_id,repriced_premium=newp,full_pnl=full,delta_pnl=d1,delta_gamma_pnl=d2,multi_greek_pnl=multi,delta_error=d1-full,delta_gamma_error=d2-full,multi_error=multi-full,**{'new_'+k:w*fac for k,w in zip(gn,z)}))
save('expected_derivative_stress_results',stress);save('expected_delta_gamma_results',stress);pd.DataFrame(stress).groupby('scenario',sort=False)[['full_pnl','delta_pnl','delta_gamma_pnl','multi_greek_pnl']].sum().to_csv('portfolio_stress_summary.csv')
# exotic examples: independent analytic digital, actual path payoff Asian
S=K=100;r=.06;q=.015;v=.25;T=.5;d2=(np.log(S/K)+(r-q-v*v/2)*T)/(v*np.sqrt(T));save('exotic_option_examples',[dict(example='cash digital call',inputs=f'S={S}; K={K}; T={T}; r={r}; q={q}; vol={v}; cash=10',result=10*np.exp(-r*T)*N(d2),unit='premium INR'),dict(example='arithmetic Asian call path payoff',inputs='fixings 95,100,110,115; K=100',result=max(np.mean([95,100,110,115])-100,0),unit='payoff INR')])
save('option_pricing_assumptions',[dict(parameter=k,value=w) for k,w in [('day_count','ACT/365F'),('annualisation',252),('multiplier',100),('dividend_yield',.015),('volatility','EWMA .94'),('currency','INR'),('settlement','cash'),('IV bracket','0 to 5 annual decimal'),('valuation','last synthetic trading date')]])
# independent quadrature checks (normal integral) and invariants; app columns pending
tests=[]
def test(name,inp,formula,expected,tol=1e-8,err=''):
 tests.append(dict(test_id=f'DX{len(tests)+1:03}',test=name,inputs=json.dumps(inp,default=lambda z:z.item() if hasattr(z,'item') else str(z)),formula=formula,expected=expected,tolerance=tol,expected_error=err,application_actual='',application_status='PENDING'))
for x in chain[(chain.days==90)&(np.isclose(chain.K/chain.S,1))].itertuples():
 S,K,r,q,v,T,t=inputs(x);s=1 if t=='call' else -1;cut=(np.log(K/S)-(r-q-v*v/2)*T)/(v*np.sqrt(T));f=lambda z:np.exp(-r*T)*max(s*(S*np.exp((r-q-v*v/2)*T+v*np.sqrt(T)*z)-K),0)*phi(z)
 p=quad(f,cut,12,epsabs=1e-10)[0] if s==1 else quad(f,-12,cut,epsabs=1e-10)[0]
 assert abs(x.premium-p)<1e-7
 test('BSM independent quadrature',inputs(x),'discounted normal integral',p,1e-7)
 for k,w in zip(gn[:5],greeks(*inputs(x))[:5]):test(k,inputs(x),'analytic derivative; compare centered finite difference',w,1e-4)
for x in par[::23]:test('put-call parity',[x['asset_id'],x['days'],x['K']],'C-P-Sexp(-qT)+Kexp(-rT)',0,1e-9)
for S,K,r,q,v,T,t in [(100,100,.06,.015,0,1,'call'),(100,110,.06,.015,.2,0,'put'),(100,100,-.02,0,.2,1,'call'),(100,200,.06,.015,.2,1,'call'),(100,20,.06,.015,.2,1,'call')]:
 test('boundary pricing',[S,K,r,q,v,T,t],'discounted payoff limit or BSM',price(S,K,r,q,v,T,t))
for x in [[0,100,.06,0,.2,1,'call'],[100,0,.06,0,.2,1,'put'],[100,100,.06,0,.2,-1,'call']]:test('invalid inputs',x,'reject domain',None,0,'INVALID_INPUT')
for x in params[::8]:
 b=next(y for y in bins if y['id']==x['id']);test('CRR tree',x,'backward induction',b['european'],1e-8)
for x in ivs:
 if x['status']=='SOLVED' and len(tests)<190:test('IV recovery',x['contract_id'],'Brent price root',x['known_vol'],1e-7)
test('invalid IV premium',[100,100,.06,0,1,110,'call'],'premium must be below discounted spot',None,0,'INVALID_PREMIUM')
for x in metrics:test('strategy max profit',x['strategy'],'piecewise extrema',x['max_profit'],1e-7)
for x in mc[::4]:test('MC statistical acceptance',x,'abs(estimate-BSM) <= 4*estimated SE; same seed repeat exact',x['BSM'],4*x['se'])
test('digital payoff',[100,100,.06,.015,.25,.5,10],'cash discount times N(d2)',10*np.exp(-.06*.5)*N((.06-.015-.25**2/2)*.5/(.25*np.sqrt(.5))))
test('Asian path payoff',[95,100,110,115,100],'max(mean(fixings)-K,0)',5)
save('validation_cases',tests)
assert len(chain)>=1000 and len(tests)>=80
assert max(abs(x['residual']) for x in par)<1e-9
assert all(x['bounds'] and x['convex'] and x['monotonic'] for x in arb)
print('contracts',len(chain),'tests',len(tests),'max parity',max(abs(x['residual']) for x in par),'IV solved',sum(x['status']=='SOLVED' for x in ivs),'max finite diff',max(x['max_abs_error'] for x in ng))
print('canonical',price(100,100,.06,.015,.25,1,'call'),price(100,100,.06,.015,.25,1,'put'))
