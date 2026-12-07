"""Development-only ETLE recorded-burden forecast, not legal violation or operational risk."""
from pathlib import Path
import csv,json,hashlib,collections,datetime as dt,math
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
import joblib
P=Path(__file__).resolve().parents[2]; L=P/'EXPERIMEN/logs'; R=P/'EXPERIMEN/results'
a=json.loads((L/'hubdat_axle_categorical_v3_manifest.json').read_text(encoding='utf-8'))
f=P/a['output'];assert hashlib.sha256(f.read_bytes()).hexdigest()==a['sha256']
def day(s):return dt.date.fromisoformat(s)
def val(r,k):
 try:
  x=float(r[k]);return x if math.isfinite(x) else None
 except (ValueError,TypeError):return None
panel=collections.defaultdict(lambda:np.zeros(5))
with f.open(encoding='utf-8-sig',newline='') as fh:
 for r in csv.DictReader(fh):
  t=r['tanggal_capture']
  # Hold last five dates out of all pilot model calculations.
  if not '2026-09-11'<=t<='2026-10-05':continue
  site=r['lokasi_cam'].strip()
  if not site:continue
  x=panel[site,day(t)];x[0]+=1
  e=val(r,'berat_lebih');j1=val(r,'jbi');j2=val(r,'jbi_reference_2')
  x[1]+=int(e is not None and e>0)
  if j1 is None or j2 is None or not(0<j1<=150000 and 0<j2<=150000):x[2]+=1
  else:x[3]+=int(j1!=j2)
  x[4]+=int(e is None)
# Site eligibility based on initial week only, not future outcomes.
start=day('2026-09-11'); end=day('2026-10-05')
sites=sorted({s for s,t in panel if t<=day('2026-09-17') and sum((s,start+dt.timedelta(days=i)) in panel for i in range(7))>=4})
def features(site,t):
 hist=[panel.get((site,t-dt.timedelta(days=i))) for i in range(1,8)]
 available=[h for h in hist if h is not None]
 if not available:return None
 cnt=np.array([h[1] for h in available]);q=np.array([(h[2]+h[3])/h[0] for h in available])
 # Quality is a conflict/missingness proxy, NOT verified sensor reliability.
 w=np.exp(-3*q); plain=float(cnt.mean()); gated=float(np.dot(w,cnt)/w.sum())
 recent=hist[0]; last=recent[1] if recent is not None else plain
 seasonal=hist[6][1] if hist[6] is not None else plain
 raw=[last,seasonal,plain,len(available),int(recent is not None),int(hist[6] is not None),t.weekday(),float(q.mean()),float(q[0]),float(np.mean([h[0] for h in available]))]
 return raw,gated
data=[];missing_targets=collections.Counter();no_history=collections.Counter()
for i in range(7,(end-start).days+1):
 t=start+dt.timedelta(days=i); split='train' if t<=day('2026-09-25') else 'cal' if t<=day('2026-09-30') else 'pilot'
 for s in sites:
  x=features(s,t)
  if x is None:no_history[split]+=1;continue
  if (s,t) not in panel:missing_targets[split]+=1;continue
  raw,gated=x;data.append((s,t,split,raw,gated,panel[s,t][1]))
def block(split):
 z=[r for r in data if r[2]==split]; X=np.array([r[3] for r in z]); G=np.column_stack([X,[r[4] for r in z]]); y=np.array([r[5] for r in z]);return z,X,G,y
tr,X,G,y=block('train');ca,C,CG,cy=block('cal');te,T,TG,ty=block('pilot')
assert len(tr)>30 and len(ca)>20 and len(te)>20
# Same hyperparameters and all quality indicators; only explicit gated history differs.
models={'ridge':make_pipeline(StandardScaler(),Ridge(alpha=10)), 'rf':RandomForestRegressor(n_estimators=100,min_samples_leaf=4,random_state=42,n_jobs=2),'candidate_rf_gate':RandomForestRegressor(n_estimators=100,min_samples_leaf=4,random_state=42,n_jobs=2)}
pred={'last_observed':T[:,0],'mean7':T[:,2],'quality_weighted_mean7':TG[:,-1]}; cp={'last_observed':C[:,0],'mean7':C[:,2],'quality_weighted_mean7':CG[:,-1]}
for k,m in models.items():
 m.fit(G if k=='candidate_rf_gate' else X,y)
 pred[k]=np.maximum(0,m.predict(TG if k=='candidate_rf_gate' else T))
 cp[k]=np.maximum(0,m.predict(CG if k=='candidate_rf_gate' else C))
def q90(x):
 n=len(x);k=math.ceil((n+1)*.9);return float(np.sort(x)[k-1]) if k<=n else None
results=[]
for k,v in pred.items():
 err=v-ty
 q=q90(abs(cy-cp[k]));lo=np.maximum(0,v-q);hi=v+q
 results.append({'method':k,'mae':float(np.mean(abs(err))),'rmse':float(np.sqrt(np.mean(err**2))),'coverage90_empirical':float(np.mean((ty>=lo)&(ty<=hi))),'mean_interval_width':float(np.mean(hi-lo))})
# Candidate N2: scale increases with lagged conflict/missingness and forecast magnitude.
v=pred['candidate_rf_gate'];s=np.sqrt(v+1)*(1+3*T[:,7]);cs=np.sqrt(cp['candidate_rf_gate']+1)*(1+3*C[:,7]);q=q90(abs(cy-cp['candidate_rf_gate'])/cs)
lo=np.maximum(0,v-q*s);hi=v+q*s
results.append({'method':'candidate_rf_gate_scaled_interval','mae':float(np.mean(abs(v-ty))),'rmse':float(np.sqrt(np.mean((v-ty)**2))),'coverage90_empirical':float(np.mean((ty>=lo)&(ty<=hi))),'mean_interval_width':float(np.mean(hi-lo))})
# Retrospective conditional ranking only among observed targets; not deployable.
ranking=[]
for frac in (.2,.5):
 for name,score in [('expected',v),('lower_bound',lo),('upper_bound',hi)]:
  captured=total=0;slots=0
  for t in sorted({r[1] for r in te}):
   ids=[i for i,r in enumerate(te) if r[1]==t];k=math.ceil(frac*len(ids));sel=sorted(ids,key=lambda i:(-score[i],i))[:k]
   captured+=sum(ty[i] for i in sel);total+=sum(ty[i] for i in ids);slots+=k
  ranking.append({'budget_fraction':frac,'ranking':name,'slots':slots,'recorded_burden_captured':int(captured),'observed_total_burden':int(total)})
report={'source_url':a['source_url'],'dataset_sha256':a['sha256'],'scope':'development-only one-day-ahead recorded positive-excess ETLE capture count on observed site-days; not true ODOL, population risk or confirmed violations','title_candidate':'Reliability-Aware Forecasting and Uncertainty-Guided Decision Support for Recorded Vehicle Overloading Burden Using ETLE Data','site_eligibility_initial_week':len(sites),'split':{'train':['2026-09-18','2026-09-25',len(tr)],'calibration':['2026-09-26','2026-09-30',len(ca)],'development_pilot':['2026-10-01','2026-10-05',len(te)],'not_used_by_pilot':['2026-10-06','2026-10-10']},'missing_targets':dict(missing_targets),'no_history':dict(no_history),'metrics':results,'ranking':ranking,'limitations':['Only 5 evaluation days; no independent final test; prior whole-period EDA exists.','Historical captures assumed available at end of day; actual ingestion/backfill timestamp not verified.','Observed day target count of recorded positive excess, not independent violation truth. Missing site-days excluded, never treated as zero.','Ranking conditional on observed target availability; not operational policy.','Quality proxy measures JBI conflict/missingness, not validated sensor reliability. Conformal coverage not guaranteed under temporal/spatial dependence.','No synthetic training data; no external empirical data.'], 'status':'PILOT_ONLY_NO_RELEASE','trained_models':3,'seed':42}
(L/'etle_pivot_pilot_v4.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
with (R/'etle_pivot_pilot_metrics_v4.csv').open('w',encoding='utf-8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
# Local only; pilot artifact, not release.
joblib.dump({'models':models,'dataset_sha256':a['sha256'],'scope':report['scope'],'status':report['status'],'feature_schema':['lag1','lag7','mean7','observed_days','lag1_present','lag7_present','weekday','quality_mean','quality_recent','mean_capture_count','gated_mean7'],'scaled_q':q},R/'etle_pivot_pilot_v4.joblib')
print(json.dumps(report,indent=2))
