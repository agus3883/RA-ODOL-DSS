"""Final bounded CLRR evaluation: no method tuning. Same actual Hubdat cohort."""
from pathlib import Path
s=Path(__file__).with_name('jbi_conflict_regret_pilot.py')
exec(compile(s.read_text(encoding='utf-8-sig').split('rows=[];exact=[]')[0],str(s),'exec'))
# Generic nondominance pruning is a control, not claimed as a new published method.
def skyline(q,ids,sign):
 if not len(ids):return ids
 v=sign*q[ids];order=np.lexsort((ids,-v[:,1],-v[:,0]))
 u=v[order,1];prev=np.r_[-np.inf,np.maximum.accumulate(u)[:-1]]
 return ids[order[u>prev]]
def search(x,ix,o,mode):
 chosen=np.zeros(len(x),bool);chosen[ix]=True;q=x/o;conf=x[:,0]!=x[:,1]
 pairs=steps=0;trace=[]
 for _ in range(20):
  si=np.flatnonzero(chosen);ui=np.flatnonzero(~chosen)
  if mode=='CLRR':
   a=si[~conf[si]];b=ui[~conf[ui]]
   si=si[conf[si]];ui=ui[conf[ui]]
   if len(a):si=np.append(si,a[np.argmin(x[a,0])])
   if len(b):ui=np.append(ui,b[np.argmax(x[b,0])])
  elif mode=='Pareto':
   si=skyline(q,si,-1);ui=skyline(q,ui,1)
  if not len(si) or not len(ui):break
  old=1-q[chosen].sum(axis=0);pairs+=len(si)*len(ui)
  mat=np.maximum(old[0]+q[si,0,None]-q[ui,0],old[1]+q[si,1,None]-q[ui,1])
  i,j=np.unravel_index(np.argmin(mat),mat.shape);trace.append(float(mat[i,j]))
  if mat[i,j]>=max(old)-1e-12:break
  chosen[si[i]]=False;chosen[ui[j]]=True;steps+=1
 return np.flatnonzero(chosen),pairs,steps,trace
prior={(r['date'],float(r['budget'])):float(r['worst']) for r in csv.DictReader((R/'jbi_conflict_regret_daily.csv').open(encoding='utf-8')) if r['method']=='CLRR'}
rows=[];sens=[];exact=[]
for day,a in sorted(groups.items()):
 x=np.asarray(a);n=len(x)
 for frac in [.05,.1,.2]:
  k=math.ceil(frac*n);o=np.array([x[top(x[:,j],k),j].sum() for j in [0,1]]);q=x/o
  t=time.perf_counter();grid=[top(w*q[:,0]+(1-w)*q[:,1],k) for w in np.linspace(0,1,21)]
  g=min(grid,key=lambda z:regrets(x,z,o).max());gridms=1000*(time.perf_counter()-t)
  times={m:[] for m in ('CLRR','Full','Pareto')};stats={}
  # Warm one pass, then rotate order across three timed passes.
  for m in times:search(x,g,o,m)
  for rep in range(3):
   order=list(times);order=order[rep:]+order[:rep]
   for mode in order:
    t=time.perf_counter();ix,pairs,steps,trace=search(x,g,o,mode);ms=1000*(time.perf_counter()-t)
    times[mode].append(ms);stats[mode]=(float(regrets(x,ix,o).max()),pairs,steps)
  assert abs(stats['CLRR'][0]-prior[day,frac])<1e-10
  assert abs(stats['CLRR'][0]-stats['Full'][0])<1e-10
  for mode,(reg,pa,st) in stats.items():
   rows.append(dict(date=day,budget=frac,method=mode,regret=reg,pairs=pa,steps=st,median_ms=float(np.median(times[mode])),grid_ms=gridms))
  # Fixed bounded severity sensitivity: s/(1+s), monotone per scenario.
  y=x/(1+x);oo=np.array([y[top(y[:,j],k),j].sum() for j in [0,1]]);qq=y/oo
  gg=min([top(w*qq[:,0]+(1-w)*qq[:,1],k) for w in np.linspace(0,1,21)],key=lambda z:regrets(y,z,oo).max())
  for mode in ('CLRR','Full','Pareto'):
   ii,pa,st,_=search(y,gg,oo,mode);sens.append(dict(date=day,budget=frac,method=mode,regret=float(regrets(y,ii,oo).max()),pairs=pa))
  for mode,ix in [('JBI1',top(qq[:,0],k)),('JBI2',top(qq[:,1],k)),('Midpoint',top(qq.mean(axis=1),k)),('WeightedGrid',gg)]:
   sens.append(dict(date=day,budget=frac,method=mode,regret=float(regrets(y,ix,oo).max()),pairs=None))
  # Scaled epigraph with fixed 1.5 s limit, validate rounded incumbent & bound.
  scale=1e6;A=np.vstack([np.r_[np.ones(n),0],np.r_[scale*q[:,0],1],np.r_[scale*q[:,1],1]])
  t=time.perf_counter();sol=milp(np.r_[np.zeros(n),1],integrality=np.r_[np.ones(n),0],bounds=Bounds(np.zeros(n+1),np.r_[np.ones(n),scale]),constraints=LinearConstraint(A,[k,scale,scale],[k,np.inf,np.inf]),options={'time_limit':1.5,'mip_rel_gap':0.0});ems=1000*(time.perf_counter()-t)
  c=stats['CLRR'][0];ub=None
  if sol.x is not None:
   z=np.rint(sol.x[:n])
   if abs(sol.x[:n]-z).max()<=1e-5 and int(z.sum())==k:ub=float(regrets(x,np.flatnonzero(z),o).max())
  rawlb=getattr(sol,'mip_dual_bound',None);lb=float(rawlb/scale) if rawlb is not None and math.isfinite(rawlb) else None
  if lb is not None and lb>min(c,ub if ub is not None else c)+1e-7:lb=None
  opt=bool(sol.status==0 and ub is not None and lb is not None and abs(ub-lb)<=1e-7)
  exact.append(dict(date=day,budget=frac,status=int(sol.status),incumbent=ub,lower_bound=lb,clrr=c,validated_optimal=opt,clrr_matches=bool(opt and abs(c-ub)<=1e-7),clrr_gap_upper=max(0,c-lb) if lb is not None else None,solver_ms=ems))
def write(n,a):
 with (R/f'clrr_final_{n}.csv').open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
write('search',rows);write('sensitivity',sens);write('milp',exact)
summary=[];sums=[]
for b in [.05,.1,.2]:
 z=[r for r in rows if r['budget']==b];ex=[r for r in exact if r['budget']==b]
 by={m:[r for r in z if r['method']==m] for m in ['CLRR','Full','Pareto']}
 rr=by['CLRR'];ss=[r for r in sens if r['budget']==b];sb={m:[r for r in ss if r['method']==m] for m in sorted(set(r['method'] for r in ss))}
 for m,v in sb.items():sums.append(dict(budget=b,method=m,mean_regret=float(np.mean([r['regret'] for r in v])),pairs=sum(r['pairs'] or 0 for r in v)))
 summary.append(dict(budget=b,cases=len(rr),same_full=sum(abs(r['regret']-t['regret'])<1e-10 for r,t in zip(rr,by['Full'])),same_pareto=sum(abs(r['regret']-t['regret'])<1e-10 for r,t in zip(rr,by['Pareto'])),pairs={m:sum(r['pairs'] for r in v) for m,v in by.items()},mean_median_refinement_ms={m:float(np.mean([r['median_ms'] for r in v])) for m,v in by.items()},mean_grid_ms=float(np.mean([r['grid_ms'] for r in rr])),milp_validated_optimal=sum(r['validated_optimal'] for r in ex),clrr_matches_optimum=sum(r['clrr_matches'] for r in ex),milp_mean_ms=float(np.mean([r['solver_ms'] for r in ex])),max_bound_gap=max((r['clrr_gap_upper'] for r in ex if r['clrr_gap_upper'] is not None),default=None),missing_bounds=sum(r['lower_bound'] is None for r in ex),bounded_same_full=sum(abs(r['regret']-t['regret'])<1e-10 for r,t in zip(sb['CLRR'],sb['Full'])),bounded_same_pareto=sum(abs(r['regret']-t['regret'])<1e-10 for r,t in zip(sb['CLRR'],sb['Pareto']))))
report=dict(dataset_sha256=m['sha256'] if isinstance(m,dict) else json.loads((L/'hubdat_axle_categorical_v3_manifest.json').read_text())['sha256'],status='COMPLETED_RETROSPECTIVE_BENCHMARK',model_fits=0,days=len(groups),timing_repeats=3,solver_time_limit=1.5,summary=summary,bounded_severity=sums,limitations=['Retrospective, not external test; no validated legal label.','Pareto pruning is generic dominance control; no claim novelty over it.','Timing is local single machine, warm-up then rotated three repetitions; grid initialization separate.','Solver certified numerical tolerance 1e-7 only; no exact mathematical global-optimality claim.','Bounded severity is sensitivity only, not a validated physical measure.'])
(L/'clrr_final_benchmark.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
