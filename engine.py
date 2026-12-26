"""Independent research calculations. Inputs annual decimals, INR per unit."""
import math, time, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import ndtr
from scipy.optimize import brentq
from scipy.linalg import solve_banded
DATA=Path(__file__).parent/'finance'
def read(name): return pd.read_csv(DATA/(name+'.csv'))
def check(S,K,r,q,sigma,T,kind):
    if not all(math.isfinite(v) for v in (S,K,r,q,sigma,T)) or S<=0 or K<=0 or sigma<0 or T<0 or kind not in ('call','put'): raise ValueError('Inputs must be finite; spot/strike positive, volatility/time nonnegative, call or put.')
def bsm(S,K,r,q,sigma,T,kind):
    check(S,K,r,q,sigma,T,kind); z=1 if kind=='call' else -1
    A=S*math.exp(-q*T); B=K*math.exp(-r*T)
    if sigma*T==0: return max(z*(A-B),0)
    d1=(math.log(S/K)+(r-q+sigma*sigma/2)*T)/(sigma*math.sqrt(T)); d2=d1-sigma*math.sqrt(T)
    return max(0.,z*(A*ndtr(z*d1)-B*ndtr(z*d2)))
def greeks(S,K,r,q,sigma,T,kind):
    check(S,K,r,q,sigma,T,kind)
    keys=['delta','gamma','vega_unit','theta_year','rho_unit','dividend_sensitivity','vanna','vomma','charm_year','vega_1pp','theta_day','rho_1pp']
    if sigma*T==0: return dict.fromkeys(keys,None)
    z=1 if kind=='call' else -1; t=math.sqrt(T); A=math.exp(-q*T); B=math.exp(-r*T)
    d1=(math.log(S/K)+(r-q+sigma*sigma/2)*T)/(sigma*t); d2=d1-sigma*t; n=math.exp(-d1*d1/2)/math.sqrt(2*math.pi)
    delta=z*A*ndtr(z*d1); gamma=A*n/(S*sigma*t); vega=S*A*n*t
    theta=-S*A*n*sigma/(2*t)-z*r*K*B*ndtr(z*d2)+z*q*S*A*ndtr(z*d1); rho=z*K*T*B*ndtr(z*d2)
    return dict(zip(keys,[delta,gamma,vega,theta,rho,-S*T*delta,-A*n*d2/sigma,vega*d1*d2/sigma,q*delta-A*n*((r-q+sigma*sigma/2)*T-math.log(S/K))/(2*sigma*T**1.5),vega/100,theta/365,rho/100]))
def black76(S,K,r,q,sigma,T,kind):
    F=S*math.exp((r-q)*T)
    return bsm(F,K,r,r,sigma,T,kind)
def crr(S,K,r,q,sigma,T,kind,n=100,american=False):
    check(S,K,r,q,sigma,T,kind); n=int(n)
    if not 1<=n<=2000: raise ValueError('Tree steps must be 1–2000.')
    z=1 if kind=='call' else -1
    if T==0: return max(z*(S-K),0)
    dt=T/n
    if sigma==0:
        ts=np.linspace(0,T,n+1); v=np.exp(-r*ts)*np.maximum(z*(S*np.exp((r-q)*ts)-K),0)
        return float(max(v) if american else v[-1])
    u=math.exp(sigma*math.sqrt(dt)); d=1/u; p=(math.exp((r-q)*dt)-d)/(u-d)
    if not 0<=p<=1: raise ValueError('CRR probability outside [0,1]; increase steps.')
    v=np.maximum(z*(S*u**(2*np.arange(n+1)-n)-K),0)
    for i in range(n-1,-1,-1):
        v=math.exp(-r*dt)*((1-p)*v[:-1]+p*v[1:])
        if american: v=np.maximum(v,z*(S*u**(2*np.arange(i+1)-i)-K))
    return float(v[0])
def iv(S,K,r,q,T,premium,kind):
    check(S,K,r,q,0,T,kind); z=1 if kind=='call' else -1
    A=S*math.exp(-q*T); B=K*math.exp(-r*T); lo=max(z*(A-B),0); hi=A if z==1 else B
    if not math.isfinite(premium) or premium<lo-1e-9 or premium>=hi: return {'status':'INVALID_BOUNDS','vol':None,'residual':None}
    if T==0 or premium-lo<1e-9: return {'status':'LOW_VEGA_OR_ZERO','vol':None,'residual':None}
    f=lambda v:bsm(S,K,r,q,v,T,kind)-premium
    if f(5)<0: return {'status':'OUTSIDE_BRACKET','vol':None,'residual':None}
    root=brentq(f,0,5,xtol=1e-12)
    if greeks(S,K,r,q,root,T,kind)['vega_unit']<1e-7: return {'status':'LOW_VEGA_OR_ZERO','vol':None,'residual':None}
    return {'status':'SOLVED','vol':root,'residual':f(root)}
def mc(S,K,r,q,sigma,T,kind,paths=10000,seed=14700,method='antithetic'):
    check(S,K,r,q,sigma,T,kind); paths=int(paths); seed=int(seed)
    if not 2<=paths<=250000 or seed<0 or method not in ('plain','antithetic','control'): raise ValueError('Invalid simulation settings.')
    start=time.perf_counter(); rng=np.random.default_rng(seed); sign=1 if kind=='call' else -1
    if method=='antithetic' and paths%2: raise ValueError('Antithetic requires even path count.')
    z=rng.normal(size=paths//2 if method=='antithetic' else paths); z=np.r_[z,-z] if method=='antithetic' else z
    st=S*np.exp((r-q-sigma*sigma/2)*T+sigma*math.sqrt(T)*z); pv=np.exp(-r*T)*np.maximum(sign*(st-K),0); raw=pv.copy()
    if method=='antithetic': pv=(pv[:paths//2]+pv[paths//2:])/2
    if method=='control':
        x=st*np.exp(-r*T)
        if np.var(x)>1e-20: pv=pv-np.cov(pv,x,ddof=1)[0,1]/np.var(x,ddof=1)*(x-S*np.exp(-q*T))
    se=float(np.std(pv,ddof=1)/math.sqrt(len(pv))) if len(pv)>1 else 0.; mean=float(np.mean(pv)); h,e=np.histogram(raw,bins=30)
    return dict(price=mean,se=se,ci=[mean-1.96*se,mean+1.96*se],paths=paths,seed=seed,method=method,runtime=time.perf_counter()-start,hist_x=((e[1:]+e[:-1])/2).tolist(),hist_y=h.tolist())
def pde(S,K,r,q,sigma,T,kind,M=200,N=400,domain=4):
    check(S,K,r,q,sigma,T,kind)
    if sigma*T==0: return bsm(S,K,r,q,sigma,T,kind)
    top=domain*max(S,K); h=top/M; dt=T/N; i=np.arange(1,M); spots=np.linspace(0,top,M+1); sign=1 if kind=='call' else -1
    v=np.maximum(sign*(spots-K),0); a=.5*sigma*sigma*i*i-.5*(r-q)*i; b=-sigma*sigma*i*i-r; c=.5*sigma*sigma*i*i+.5*(r-q)*i
    # Implicit Euler, tridiagonal. Switch to upwind where central convection loses monotonicity.
    bad=(a<0)|(c<0); drift=(r-q)*i
    a[bad]=.5*sigma*sigma*i[bad]**2+np.maximum(-drift[bad],0); c[bad]=.5*sigma*sigma*i[bad]**2+np.maximum(drift[bad],0); b[bad]=-a[bad]-c[bad]-r
    ab=np.zeros((3,M-1)); ab[0,1:]=-dt*c[:-1]; ab[1]=1-dt*b; ab[2,:-1]=-dt*a[1:]
    for j in range(1,N+1):
        tau=j*dt; lower=0 if sign==1 else K*math.exp(-r*tau); upper=max(top*math.exp(-q*tau)-K*math.exp(-r*tau),0) if sign==1 else 0
        rhs=v[1:-1].copy(); rhs[0]+=dt*a[0]*lower; rhs[-1]+=dt*c[-1]*upper; v=np.r_[lower,solve_banded((1,1),ab,rhs),upper]
    return float(np.interp(S,spots,v))
def args(row): return tuple(row[k] for k in ('S','K','r','q','sigma','T','option_type'))
def strategy(legs,spot=100):
    if not 1<=len(legs)<=30: raise ValueError('Use 1–30 legs.')
    for l in legs:
        if l['option_type'] not in ('call','put','stock') or l['K']<0 or l['premium']<0 or l['multiplier']<=0 or l['quantity']!=int(l['quantity']): raise ValueError('Invalid strategy leg.')
    debit=sum(l['quantity']*l['multiplier']*l['premium'] for l in legs); cost=sum(abs(l['quantity'])*l['multiplier']*l.get('transaction_cost_per_unit',.02) for l in legs)
    def payoff(x): return sum(l['quantity']*l['multiplier']*(x if l['option_type']=='stock' else max((1 if l['option_type']=='call' else -1)*(x-l['K']),0)) for l in legs)
    knots=sorted({0,*[float(l['K']) for l in legs if l['option_type']!='stock']}); vals=[payoff(x)-debit-cost for x in knots]; slope=sum(l['quantity']*l['multiplier'] for l in legs if l['option_type'] in ('call','stock'))
    roots=[]
    for a,b,va,vb in zip(knots,knots[1:],vals,vals[1:]):
        if va==0: roots.append(a)
        if va*vb<0: roots.append(a-va*(b-a)/(vb-va))
    if vals[-1]==0: roots.append(knots[-1])
    if slope and -vals[-1]/slope>0: roots.append(knots[-1]-vals[-1]/slope)
    x=np.linspace(0,max(spot*1.8,knots[-1]*1.4,1),141)
    return dict(debit=debit,cost=cost,max_profit=None if slope>0 else max(vals),max_loss=None if slope<0 else max(0,-min(vals)),breakevens=roots,x=x.tolist(),payoff=[payoff(z) for z in x],pnl=[payoff(z)-debit-cost for z in x])
def stress(spot_shock=.1,vol_change=.05,rate_change=0,elapsed_days=0):
    if spot_shock<=-1 or elapsed_days<0: raise ValueError('Spot shock must exceed -100%; elapsed time cannot be negative.')
    rows=[]
    for l in read('derivatives_portfolio').to_dict('records'):
        S,K,r,q,v,T,k=args(l); a=l['quantity']*l['multiplier']; g=greeks(S,K,r,q,v,T,k); ds=S*spot_shock; dv=max(0,v+vol_change)-v; dt=min(T,elapsed_days/365); new=bsm(S+ds,K,r+rate_change,q,v+dv,T-dt,k)
        delta=a*g['delta']*ds; dg=delta+.5*a*g['gamma']*ds*ds; multi=dg+a*(g['vega_unit']*dv+g['theta_year']*dt+g['rho_unit']*rate_change)
        rows.append(dict(contract_id=l['contract_id'],asset_id=l['asset_id'],quantity=l['quantity'],value=a*l['premium'],delta=a*g['delta'],gamma=a*g['gamma'],vega_1pp=a*g['vega_1pp'],theta_day=a*g['theta_day'],full=a*(new-l['premium']),linear=delta,quadratic=dg,multi=multi))
    return rows
def hedge(paths=500,seed=47,realized=.25,cost=.001):
    if not 10<=paths<=5000 or not 0<=realized<=2 or not 0<=cost<=.05: raise ValueError('Invalid hedge settings.')
    r=.06;q=.015;vol=.25;dt=1/252;S=100;K=100
    rng=np.random.default_rng(seed); z=rng.normal(size=(paths,252)); levels=np.c_[np.full(paths,S),S*np.exp(np.cumsum((r-q-realized**2/2)*dt+realized*np.sqrt(dt)*z,axis=1))]
    out=[]
    def delta(s,t): return 100*np.exp(-q*t)*ndtr((np.log(s/K)+(r-q+vol**2/2)*t)/(vol*np.sqrt(t)))
    for interval in (1,5,21):
        for fee in (0,cost):
            shares=delta(levels[:,0],1); cash=np.full(paths,bsm(S,K,r,q,vol,1,'call')*100)-shares*S-abs(shares)*S*fee
            for i in range(1,253):
                cash=cash*np.exp(r*dt)+q*shares*levels[:,i-1]*dt
                if i<252 and i%interval==0:
                    target=delta(levels[:,i],1-i*dt); diff=target-shares;cash-=diff*levels[:,i]+abs(diff)*levels[:,i]*fee;shares=target
            pnl=cash+shares*levels[:,-1]-abs(shares)*levels[:,-1]*fee-100*np.maximum(levels[:,-1]-K,0)
            out.append(dict(interval=interval,cost=fee,mean=float(pnl.mean()),std=float(pnl.std(ddof=1)),p05=float(np.quantile(pnl,.05)),p95=float(np.quantile(pnl,.95)),pnl=pnl.tolist()))
    return out
