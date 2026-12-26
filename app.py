from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from functools import lru_cache
import json, webbrowser, threading, argparse, os
from engine import *
from validate import run
ROOT=Path(__file__).parent
def clean(obj):
    if isinstance(obj,dict): return {k:clean(v) for k,v in obj.items()}
    if isinstance(obj,(list,tuple)): return [clean(v) for v in obj]
    if isinstance(obj,(np.integer,np.floating)): obj=obj.item()
    if isinstance(obj,float) and not math.isfinite(obj): return None
    return obj
@lru_cache
def dataset():
    chain=read('synthetic_option_chain'); master=read('underlying_asset_master'); surf=read('expected_volatility_surface')
    positions=stress(0,0,0,0)
    return {'chain':chain.to_dict('records'),'assets':master.to_dict('records'),'surface':surf.to_dict('records'),'strategies':read('option_strategy_definitions').to_dict('records'),'scenarios':read('stress_scenario_assumptions').to_dict('records'),'positions':positions,'validation':run().to_dict('records')}
def pricing(p):
    a=tuple(float(p[k]) for k in ('S','K','r','q','sigma','T'))+(p['kind'],); S,K,r,q,v,T,k=a; check(*a)
    if not (S<=1e7 and K<=1e7 and abs(r)<=1 and abs(q)<=1 and v<=3 and T<=30): raise ValueError('Use spot/strike ≤ 10m, rates within ±100%, volatility ≤300%, maturity ≤30 years.')
    n=int(p.get('steps',200)); price=bsm(*a); gr=greeks(*a); models={'Black–Scholes':price,'Black–76':black76(*a)}
    for label,american in [('CRR European',False),('CRR American',True)]:
        try: models[label]=crr(*a,n,american)
        except ValueError: models[label]=None
    xs=np.linspace(S*.6,S*1.4,81); curve=[bsm(x,K,r,q,v,T,k) for x in xs]; intrinsic=[max((1 if k=='call' else -1)*(x-K),0) for x in xs]
    gs=[greeks(x,K,r,q,v,T,k) for x in xs]
    return {'price':price,'greeks':gr,'models':models,'x':xs.tolist(),'curve':curve,'intrinsic':intrinsic,'curves':{key:[g[key] for g in gs] for key in ['delta','gamma','vega_1pp','theta_day']},'parity':bsm(S,K,r,q,v,T,'call')-bsm(S,K,r,q,v,T,'put')-S*math.exp(-q*T)+K*math.exp(-r*T),'forward':S*math.exp((r-q)*T),'intrinsic_now':max((1 if k=='call' else -1)*(S-K),0)}
def dispatch(path,p):
    if path=='price': return pricing(p)
    if path=='iv': return iv(float(p['S']),float(p['K']),float(p['r']),float(p['q']),float(p['T']),float(p['premium']),p['kind'])
    if path=='numerical':
        a=tuple(float(p[k]) for k in ('S','K','r','q','sigma','T'))+(p['kind'],); pricing(p); base=bsm(*a)
        tree=[]
        for n in [5,10,25,50,100,200,500]:
            try: tree.append([n,crr(*a,n)])
            except ValueError: tree.append([n,None])
        mesh=[[m,pde(*a,m,m*2)] for m in (100,200,400,800)]
        return {'base':base,'tree':tree,'mesh':mesh,'domain_check':pde(*a,800,1600,6),'mc':mc(*a,int(p['paths']),int(p['seed']),p['method'])}
    if path=='strategy': return strategy(p['legs'],float(p.get('spot',100)))
    if path=='stress': return stress(*[float(p[k]) for k in ('spot_shock','vol_change','rate_change','elapsed_days')])
    if path=='hedge': return hedge(int(p['paths']),int(p['seed']),float(p['realized']),float(p['cost']))
    raise ValueError('Unknown operation')
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'web'),**kw)
    def send_json(self,data,status=200):
        body=json.dumps(clean(data),allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
    def do_GET(self):
        if self.path=='/api/data':
            try:self.send_json(dataset())
            except Exception as e:self.send_json({'error':str(e)},500)
        else: super().do_GET()
    def do_POST(self):
        try:
            if not self.path.startswith('/api/'): raise ValueError('Invalid request')
            n=int(self.headers.get('Content-Length',0)); p=json.loads(self.rfile.read(min(n,1000000)));self.send_json(dispatch(self.path[5:],p))
        except Exception as e:self.send_json({'error':str(e)},400)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8050);parser.add_argument('--no-browser',action='store_true');a=parser.parse_args(); server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler);url=f'http://127.0.0.1:{a.port}';print('DERIVEX research studio:',url,flush=True)
    if not a.no_browser:threading.Timer(.8,lambda:webbrowser.open(url)).start()
    try:server.serve_forever()
    except KeyboardInterrupt: server.server_close()
