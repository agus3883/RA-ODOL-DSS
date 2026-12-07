"""V5 development pilot: same V4 panel and chronology; no final test."""
from pathlib import Path
# Reuse only the data construction portion of the frozen V4 script.
parent=Path(__file__).with_name('etle_pivot_pilot_v4.py')
prefix=parent.read_text(encoding='utf-8').split('# Same hyperparameters and all quality indicators;')[0]
assert 'tr,X,G,y=block' in prefix
exec(compile(prefix,str(parent),'exec'))
from sklearn.linear_model import PoissonRegressor,HuberRegressor
from sklearn.metrics import mean_absolute_error
def ridge():return make_pipeline(StandardScaler(),Ridge(alpha=10))
def clip(v):return np.maximum(0,v)
def make_z(A,B,v,quality):
 scale=np.sqrt(v+1)
 z=np.column_stack([np.log1p(v),(A[:,0]-A[:,2])/scale,A[:,3]/7])
 if quality:
  q=A[:,7]; recent=A[:,8]
  z=np.column_stack([z,q,recent-q,(B[:,-1]-A[:,2])/scale,q*(A[:,0]-A[:,2])/scale])
 return z
# Chronological cross-fitted residuals, only within training period.
train_dates=np.array([r[1] for r in tr])
oo=[]; targets=[]; z0=[];z1=[]
for t in sorted(set(train_dates))[4:]:
 prev=train_dates<t; current=train_dates==t
 m=ridge().fit(X[prev],y[prev]);v=clip(m.predict(X[current]))
 z0.append(make_z(X[current],G[current],v,False))
 z1.append(make_z(X[current],G[current],v,True))
 targets.extend((y[current]-v)/np.sqrt(v+1))
 oo.extend(str(t) for _ in v)
base=ridge().fit(X,y)
generic=ridge().fit(np.vstack(z0),targets); conflict=ridge().fit(np.vstack(z1),targets)
direct=ridge().fit(G,y)
poisson=make_pipeline(StandardScaler(),PoissonRegressor(alpha=1,max_iter=500)).fit(X,y)
def forecast(A,B):
 v=clip(base.predict(A)); s=np.sqrt(v+1)
 return {'last_observed':A[:,0],'mean7':A[:,2],'ridge':v,'ridge_direct_gate':clip(direct.predict(B)),
 'poisson':clip(poisson.predict(A)),
 'ridge_generic_residual':clip(v+s*generic.predict(make_z(A,B,v,False))),
 'v5_conflict_residual':clip(v+s*conflict.predict(make_z(A,B,v,True)))}
pp=forecast(T,TG);pc=forecast(C,CG)
def quant(a):
 k=math.ceil((len(a)+1)*.9);assert k<=len(a)
 return float(np.sort(a)[k-1])
def interval(v,c,scale,cs):
 q=quant(abs(cy-c)/cs);return clip(v-q*scale),v+q*scale,q
def metrics(name,v,lo,hi):
 score=hi-lo+20*np.maximum(lo-ty,0)+20*np.maximum(ty-hi,0)
 return {'method':name,'mae':float(np.mean(abs(v-ty))),'rmse':float(np.sqrt(np.mean((v-ty)**2))),'coverage':float(np.mean((ty>=lo)&(ty<=hi))),'width':float(np.mean(hi-lo)),'interval_score':float(np.mean(score))}
out=[]
for k,v in pp.items():
 lo,hi,_=interval(v,pc[k],np.ones(len(v)),np.ones(len(cy)))
 out.append(metrics(k,v,lo,hi))
v=pp['v5_conflict_residual'];c=pc['v5_conflict_residual']
lo0,hi0,q0=interval(v,c,np.sqrt(v+1),np.sqrt(c+1))
lo,hi,q=interval(v,c,np.sqrt(v+1)*(1+3*T[:,7]),np.sqrt(c+1)*(1+3*C[:,7]))
out.extend([metrics('v5_magnitude_interval',v,lo0,hi0),metrics('v5_conflict_interval',v,lo,hi)])
ranking=[]
for frac in (.2,.5):
 for name,score in [('persistence',pp['last_observed']),('ridge',pp['ridge']),('v5_expected',v),('v5_lower',lo),('v5_upper',hi)]:
  captured=total=slots=0
  for t in sorted({r[1] for r in te}):
   ids=[i for i,r in enumerate(te) if r[1]==t];k=math.ceil(frac*len(ids));sel=sorted(ids,key=lambda i:(-score[i],i))[:k]
   captured+=sum(ty[i] for i in sel);total+=sum(ty[i] for i in ids);slots+=k
  ranking.append({'fraction':frac,'policy':name,'slots':slots,'captured':int(captured),'total':int(total),'capture_pct':100*captured/total})
ref=json.loads((L/'etle_pivot_pilot_v4.json').read_text(encoding='utf-8'))
assert len(tr)==234 and len(ca)==147 and len(te)==135
assert abs(out[2]['mae']-next(x['mae'] for x in ref['metrics'] if x['method']=='ridge'))<1e-8
r={'source_url':a['source_url'],'dataset_sha256':a['sha256'],'v4_script_sha256':hashlib.sha256(parent.read_bytes()).hexdigest(),'status':'DEVELOPMENT_ONLY','split':ref['split'],'oof_residual_rows':len(targets),'oof_dates':sorted(set(oo)),'model_fits':9,'metrics':out,'ranking':ranking,'limitations':ref['limitations']+['V5 design informed by V4 development results; same five days reused, not an independent test.','Conflict proxy uses lagged missingness and disagreement combined; not independent measurement truth.','N3 compares ranking policies only; no claimed causal inspection benefit.','Fixed initial alpha and scaling, no parameter search on reserved dates.']}
(L/'etle_pivot_pilot_v5.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
for name,rows in [('metrics',out),('ranking',ranking)]:
 with (R/f'etle_pivot_v5_{name}.csv').open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
joblib.dump({'base':base,'generic_residual':generic,'conflict_residual':conflict,'direct_gate':direct,'poisson':poisson,'interval_q':q,'status':'DEVELOPMENT_ONLY','dataset_sha256':a['sha256']},R/'etle_pivot_pilot_v5.joblib')
print(json.dumps(r,indent=2))
