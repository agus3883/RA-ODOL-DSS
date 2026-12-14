"""Reserved temporal evaluation on accessible Hubdat data. No model fitting."""
from pathlib import Path
import json,hashlib,zipfile,csv,math,datetime as dt
import numpy as np
import joblib
P=Path(__file__).resolve().parents[2]; L=P/'EXPERIMEN/logs'; R=P/'EXPERIMEN/results'; D=P/'DOWNLOADS'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
gate=json.loads((L/'etle_v5_expansion_gate.json').read_text(encoding='utf-8'))
v4=P/'EXPERIMEN/code/etle_pivot_pilot_v4.py';v5=P/'EXPERIMEN/code/etle_pivot_pilot_v5.py'
assert sha(v4)==gate['v4_script_sha256'] and sha(v5)==gate['v5_script_sha256']
for ver in (4,5):
 z=D/f'RA-ODOL-DSS_JOIV_ETLE_Pilot_V{ver}_LOCAL.zip'; m=json.loads((D/f'etle_pilot_v{ver}_manifest.json').read_text(encoding='utf-8'))
 assert sha(z)==m['sha256']
 model=R/f'etle_pivot_pilot_v{ver}.joblib'
 with zipfile.ZipFile(z) as zz:assert zz.read(f'EXPERIMEN/results/{model.name}')==model.read_bytes()
# Reuse exact data construction, extending only its upper cutoff.
prefix=v4.read_text(encoding='utf-8').split('# Same hyperparameters and all quality indicators;')[0]
assert prefix.count('2026-10-05')==2
exec(compile(prefix.replace('2026-10-05','2026-10-10'),str(v4),'exec'))
assert len(tr)==234 and len(ca)==147 and len(sites)==31
# T contains original development and reserved days; no estimator ever fits on T.
saved=joblib.load(R/'etle_pivot_pilot_v5.joblib'); rf=joblib.load(R/'etle_pivot_pilot_v4.joblib')
assert saved['dataset_sha256']==rf['dataset_sha256']==a['sha256']
def clip(v):return np.maximum(0,v)
def make_z(A,B,v,quality):
 s=np.sqrt(v+1);z=np.column_stack([np.log1p(v),(A[:,0]-A[:,2])/s,A[:,3]/7])
 if quality:
  q=A[:,7];z=np.column_stack([z,q,A[:,8]-q,(B[:,-1]-A[:,2])/s,q*(A[:,0]-A[:,2])/s])
 return z
def pred(A,B):
 v=clip(saved['base'].predict(A));s=np.sqrt(v+1)
 return {'last_observed':A[:,0],'mean7':A[:,2],'quality_weighted_mean7':B[:,-1],'ridge':v,'ridge_direct_gate':clip(saved['direct_gate'].predict(B)),'poisson':clip(saved['poisson'].predict(A)),'rf':clip(rf['models']['rf'].predict(A)),'candidate_rf_gate':clip(rf['models']['candidate_rf_gate'].predict(B)),'ridge_generic_residual':clip(v+s*saved['generic_residual'].predict(make_z(A,B,v,False))),'v5_conflict_residual':clip(v+s*saved['conflict_residual'].predict(make_z(A,B,v,True)))}
dates=np.array([str(r[1]) for r in te]); dev=dates<='2026-10-05'; test=dates>='2026-10-06'
assert int(dev.sum())==135 and test.sum()>0
pc=pred(C,CG); pd=pred(T[dev],TG[dev])
for ver in (4,5):
 rep=json.loads((L/f'etle_pivot_pilot_v{ver}.json').read_text(encoding='utf-8'))
 for row in rep['metrics']:
  k=row['method']
  if k in pd:assert abs(np.mean(abs(pd[k]-ty[dev]))-row['mae'])<1e-7,(k,row)
print('Frozen model and development parity PASS',flush=True)
A=T[test];B=TG[test];Y=ty[test];dd=dates[test];pp=pred(A,B)
def quant(x):return float(np.sort(x)[math.ceil((len(x)+1)*.9)-1])
def interval(k,s,cs):
 v=pp[k];q=quant(abs(cy-pc[k])/cs);return clip(v-q*s),v+q*s,q
def metric(k,v,lo,hi):
 return {'method':k,'mae':float(np.mean(abs(v-Y))),'rmse':float(np.sqrt(np.mean((v-Y)**2))),'coverage':float(np.mean((Y>=lo)&(Y<=hi))),'width':float(np.mean(hi-lo)),'interval_score':float(np.mean(hi-lo+20*np.maximum(lo-Y,0)+20*np.maximum(Y-hi,0)))}
metrics=[]; bounds={}
for k,v in pp.items():
 lo,hi,q=interval(k,np.ones(len(Y)),np.ones(len(cy)));metrics.append(metric(k,v,lo,hi));bounds[k]=(lo,hi)
k='v5_conflict_residual';v=pp[k];c=pc[k]
for name,s,cs in [('v5_magnitude_interval',np.sqrt(v+1),np.sqrt(c+1)),('v5_conflict_interval',np.sqrt(v+1)*(1+3*A[:,7]),np.sqrt(c+1)*(1+3*C[:,7]))]:
 lo,hi,q=interval(k,s,cs);metrics.append(metric(name,v,lo,hi));bounds[name]=(lo,hi)
 if name=='v5_conflict_interval':assert abs(q-saved['interval_q'])<1e-9
lo,hi=bounds['v5_conflict_interval']
ranking=[]
for frac in (.2,.5):
 for name,score in [('persistence',pp['last_observed']),('ridge',pp['ridge']),('generic_residual',pp['ridge_generic_residual']),('v5_expected',v),('v5_lower',lo),('v5_upper',hi)]:
  captured=slots=0
  for t in sorted(set(dd)):
   ids=np.flatnonzero(dd==t);n=math.ceil(frac*len(ids));sel=sorted(ids,key=lambda i:(-score[i],i))[:n]
   captured+=sum(Y[i] for i in sel);slots+=n
  ranking.append({'fraction':frac,'policy':name,'slots':slots,'captured':int(captured),'total':int(Y.sum()),'capture_pct':100*captured/Y.sum()})
daily=[]; paired=[]
for t in sorted(set(dd)):
 ix=dd==t
 daily.append({'date':t,'observed_cells':int(ix.sum()),'missing_cells':len(sites)-int(ix.sum()),'recorded_burden':int(Y[ix].sum()),'v5_mae':float(np.mean(abs(v[ix]-Y[ix]))),'generic_mae':float(np.mean(abs(pp['ridge_generic_residual'][ix]-Y[ix]))),'ridge_mae':float(np.mean(abs(pp['ridge'][ix]-Y[ix])))})
for k in ['ridge_generic_residual','ridge','last_observed']:
 delta=abs(v-Y)-abs(pp[k]-Y);loo=[float(np.mean(delta[dd!=t])) for t in sorted(set(dd))]
 paired.append({'control':k,'mae_difference_v5_minus_control':float(delta.mean()),'days_v5_better':sum(float(delta[dd==t].mean())<0 for t in sorted(set(dd))),'loo_min':min(loo),'loo_max':max(loo)})
r={'date':'2026-12-14','source_url':a['source_url'],'dataset_sha256':a['sha256'],'status':'RESERVED_TEMPORAL_EVALUATION_ONLY','protocol_sha256':sha(P/'EXPERIMEN/code/ETLE_V5_AVAILABLE_DATA_EVALUATION.md'),'v5_model_sha256':sha(R/'etle_pivot_pilot_v5.joblib'),'v4_model_sha256':sha(R/'etle_pivot_pilot_v4.joblib'),'model_fits':0,'development_parity':True,'train_cells':len(tr),'calibration_cells':len(ca),'development_cells':int(dev.sum()),'reserved_cells':int(test.sum()),'eligible_sites':len(sites),'reserved_dates':sorted(set(dd)),'potential_cells':len(sites)*5,'unknown_cells':len(sites)*5-int(test.sum()),'metrics':metrics,'ranking':ranking,'daily':daily,'paired_descriptive':paired,'limitations':['Five reserved days within previously descriptively examined dataset, not independent external test.','Observed target cells only; missing camera-days are unknown, not zero.','Rolling actual lagged captures assumed available; ingestion/coverage unverified.','No legal ground truth, OD label or population risk.','No fitting or tuning on reserved outcomes; no statistical significance claim from five day blocks.','Conditional ranking only; no operational effectiveness.']}
(L/'etle_v5_reserved_evaluation.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
for name,rows in [('metrics',metrics),('ranking',ranking),('daily',daily),('paired',paired)]:
 with (R/f'etle_v5_reserved_{name}.csv').open('w',encoding='utf-8',newline='') as fh:
  w=csv.DictWriter(fh,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(json.dumps(r,indent=2))
