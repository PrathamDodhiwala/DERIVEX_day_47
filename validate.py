import json, math
from engine import *
def run():
    cases=read('validation_cases'); chain=read('synthetic_option_chain').set_index('contract_id'); legs=read('option_strategy_definitions'); results=[]
    for row in cases.to_dict('records'):
        name=row['test']; x=json.loads(row['inputs']); expected=row['expected']; tol=row['tolerance']; actual=None; ok=False
        try:
            if name in ('BSM independent quadrature','boundary pricing','invalid inputs'): actual=bsm(*x)
            elif name in ('delta','gamma','vega_unit','theta_year','rho_unit'): actual=greeks(*x)[name]
            elif name=='put-call parity':
                g=chain[(chain.asset_id==x[0])&(chain.days==x[1])&np.isclose(chain.K,x[2])]; a=args(g.iloc[0]); S,K,r,q,v,T,k=a; actual=bsm(S,K,r,q,v,T,'call')-bsm(S,K,r,q,v,T,'put')-S*math.exp(-q*T)+K*math.exp(-r*T)
            elif name=='CRR tree': actual=crr(*args(x),x['steps'])
            elif name=='IV recovery':
                l=chain.loc[x]; S,K,r,q,v,T,k=args(l); actual=iv(S,K,r,q,T,l.premium,k)['vol']
            elif name=='invalid IV premium':
                actual=iv(*x)['status']; ok=actual=='INVALID_BOUNDS'
            elif name=='strategy max profit': actual=strategy(legs[legs.strategy==x].to_dict('records'))['max_profit']; actual='unbounded' if actual is None else actual
            elif name=='MC statistical acceptance': actual=mc(100,100,.06,.015,.25,1,x['option_type'],x['paths'],x['seed'],x['method'])['price']
            elif name=='digital payoff':
                S,K,r,q,v,T,c=x; d2=(math.log(S/K)+(r-q-v*v/2)*T)/(v*math.sqrt(T)); actual=c*math.exp(-r*T)*ndtr(d2)
            elif name=='Asian path payoff': actual=max(np.mean(x[:-1])-x[-1],0)
            if name not in ('invalid inputs','invalid IV premium'):
                ok=actual==expected if isinstance(actual,str) else actual is not None and abs(float(actual)-float(expected))<=tol
        except ValueError:
            ok=name=='invalid inputs';actual='REJECTED'
        except Exception as e: actual=str(e)
        results.append(dict(test_id=row['test_id'],test=name,expected=expected,tolerance=tol,actual=actual,status='PASS' if ok else 'FAIL'))
    return pd.DataFrame(results)
if __name__=='__main__':
    v=run();v.to_csv('validation_results.csv',index=False); print(v.status.value_counts().to_string());print(v[v.status=='FAIL'].to_string(index=False))
