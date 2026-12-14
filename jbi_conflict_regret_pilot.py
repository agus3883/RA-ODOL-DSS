"""Retrospective two-scenario arithmetic robustness; no legal ground truth."""
from pathlib import Path
import csv,json,hashlib,math,collections,time
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
P=Path(__file__).resolve().parents[2];L=P/'EXPERIMEN/logs';R=P/'EXPERIMEN/results'
m=json.loads((L/'hubdat_axle_categorical_v3_manifest.json').read_text(encoding='utf-8'))
f=P/m['output'];assert hashlib.sha256(f.read_bytes()).hexdigest()==m['sha256']
def num(r,k):
 try:
  x=float(r[k]);return x if math.isfinite(x) else None
 except (ValueError,TypeError):return None
groups=collections.defaultdict(list);flow=collections.Counter()
with f.open(encoding='utf-8-sig',newline='') as h:
 for r in csv.DictReader(h):
  flow['input']+=1;t=r['tanggal_capture']
  if not '2026-09-11'<=t<='2026-10-10':flow['outside_period']+=1;continue
  w,j,k,e=[num(r,x) for x in ['berat_timbang','jbi','jbi_reference_2','berat_lebih']]
  if any(x is None for x in [w,j,k,e]):flow['missing']+=1;continue
  if not(1<=w<=150000 and 1<=j<=150000 and 1<=k<=150000 and 0<=e<=w):flow['bounds']+=1;continue
  groups[t].append([max(0,(w-j)/j),max(0,(w-k)/k)]);flow['eligible']+=1
assert flow['eligible']==69419 and flow['input']==85655
def top(s,k):return np.argsort(-s,kind='stable')[:k]
def regrets(x,ix,o):return np.maximum(0,1-x[ix].sum(axis=0)/o)
def refine(x,ix,o):
 chosen=np.zeros(len(x),bool);chosen[ix]=True
 # Normalized values; stable raw scores order the same under each scenario.
 q=x/o;conf=x[:,0]!=x[:,1];steps=0
 for _ in range(20):
  si=np.flatnonzero(chosen&conf);ui=np.flatnonzero(~chosen&conf)
  a=np.flatnonzero(chosen&~conf);b=np.flatnonzero(~chosen&~conf)
  if len(a):si=np.append(si,a[np.argmin(x[a,0])])
  if len(b):ui=np.append(ui,b[np.argmax(x[b,0])])
  if not len(si) or not len(ui):break
  old=1-q[chosen].sum(axis=0)
  mat=np.maximum(old[0]+q[si,0,None]-q[ui,0],old[1]+q[si,1,None]-q[ui,1])
  i,j=np.unravel_index(np.argmin(mat),mat.shape)
  if mat[i,j]>=max(old)-1e-12:break
  chosen[si[i]]=False;chosen[ui[j]]=True;steps+=1
 return np.flatnonzero(chosen),steps
rows=[];exact=[]
for day,a in sorted(groups.items()):
 x=np.asarray(a);n=len(x)
 for frac in [.05,.1,.2]:
  k=math.ceil(frac*n);o=np.array([x[top(x[:,j],k),j].sum() for j in [0,1]]);assert min(o)>0
  q=x/o
  methods={'JBI1':top(q[:,0],k),'JBI2':top(q[:,1],k),'Midpoint':top(q.mean(axis=1),k),'Lower':top(q.min(axis=1),k),'Upper':top(q.max(axis=1),k),'ConflictFirst':top(abs(x[:,0]-x[:,1]),k)}
  start=time.perf_counter()
  grid=[top(a*q[:,0]+(1-a)*q[:,1],k) for a in np.linspace(0,1,21)]
  g=min(grid,key=lambda z:regrets(x,z,o).max());tg=time.perf_counter()-start
  start=time.perf_counter();c,steps=refine(x,g,o);tc=time.perf_counter()-start
  methods['WeightedGrid']=g;methods['CLRR']=c
  assert len(set(c))==k and regrets(x,c,o).max()<=regrets(x,g,o).max()+1e-10
  for name,ix in methods.items():
   rr=regrets(x,ix,o);rows.append(dict(date=day,budget=frac,n=n,k=k,method=name,r1=float(rr[0]),r2=float(rr[1]),worst=float(max(rr)),steps=steps if name=='CLRR' else 0,seconds=tg+tc if name=='CLRR' else tg if name=='WeightedGrid' else None))
  if day==min(groups):
   # epigraph: q1*z+t>=1; q2*z+t>=1; sum z=k
   A=np.vstack([np.r_[np.ones(n),0],np.r_[q[:,0],1],np.r_[q[:,1],1]])
   sol=milp(np.r_[np.zeros(n),1],integrality=np.r_[np.ones(n),0],bounds=Bounds(np.zeros(n+1),np.ones(n+1)),constraints=LinearConstraint(A,[k,1,1],[k,np.inf,np.inf]),options={'time_limit':1.0})
   exact.append(dict(date=day,budget=frac,status=int(sol.status),objective=float(sol.fun) if sol.fun is not None else None,dual_bound=float(sol.mip_dual_bound) if getattr(sol,'mip_dual_bound',None) is not None else None,gap=float(sol.mip_gap) if getattr(sol,'mip_gap',None) is not None else None,clrr=float(regrets(x,c,o).max())))
summary=[]
for frac in [.05,.1,.2]:
 sub=[r for r in rows if r['budget']==frac]
 for name in methods:
  z=[r for r in sub if r['method']==name];summary.append(dict(budget=frac,method=name,mean_worst=float(np.mean([r['worst'] for r in z])),max_worst=max(r['worst'] for r in z),mean_r1=float(np.mean([r['r1'] for r in z])),mean_r2=float(np.mean([r['r2'] for r in z]))))
wins=[]
for frac in [.05,.1,.2]:
 g=[r for r in rows if r['budget']==frac and r['method']=='WeightedGrid'];c=[r for r in rows if r['budget']==frac and r['method']=='CLRR'];wins.append(dict(budget=frac,strict_wins=sum(a['worst']>b['worst']+1e-10 for a,b in zip(g,c)),mean_grid_ms=1000*np.mean([r['seconds'] for r in g]),mean_clrr_ms=1000*np.mean([r['seconds'] for r in c]),total_swaps=sum(r['steps'] for r in c)))
rep=dict(source=m['source_url'],dataset_sha256=m['sha256'],flow=dict(flow),days=len(groups),summary=summary,comparison=wins,exact_spot_checks=exact,model_fits=0,status='RETROSPECTIVE_PILOT_ONLY',limitations=['Scenario scores are arithmetic proxies, not legal labels or verified uncertainty bounds','All dates previously inspected descriptively; no independent test','Matched budget on complete-reference subset only','Nested refinement nonincrease is guaranteed; novelty and practical benefit not established','No ground truth, permission or operational release'])
for name,data in [('daily',rows),('summary',summary)]:
 with (R/f'jbi_conflict_regret_{name}.csv').open('w',encoding='utf-8',newline='') as h:
  w=csv.DictWriter(h,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
(L/'jbi_conflict_regret_pilot.json').write_text(json.dumps(rep,indent=2),encoding='utf-8')
print(json.dumps(rep,indent=2))
