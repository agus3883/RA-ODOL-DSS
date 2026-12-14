/* Cross-runtime reproduction of existing Python experiment, not a new independent test. */
require('./clrr_local_data.js');const {solve}=require('./clrr_engine.js');const fs=require('fs'),path=require('path');
const d=globalThis.CLRR_DATA, key=(r)=>r.date+'|'+Number(r.budget)+'|'+r.method;
const maps=[d.pilot,d.search,d.sensitivity].map(rs=>new Map(rs.map(r=>[key(r),r])));
let n=0,pass=0,max=0,pairChecks=0,pairMatch=0,stepChecks=0,stepMatch=0,selectedCases=0,errors=[];
const groups={pilot:{n:0,pass:0},exchange:{n:0,pass:0},bounded:{n:0,pass:0}};
function check(g,actual,expected,id,prop){
 n++;groups[g].n++;let delta=Math.abs(actual.regret-Number(expected[prop]));max=Math.max(max,delta);
 if(delta<=1e-10){pass++;groups[g].pass++;}else errors.push({id,delta});
 if(expected.pairs!==undefined&&expected.pairs!==''){pairChecks++;if(actual.pairs===Number(expected.pairs))pairMatch++;}
 if(g==='exchange'){stepChecks++;if(actual.steps===Number(expected.steps))stepMatch++;}
}
for(const day of d.dates)for(const budget of [.05,.1,.2]){
 const a=solve(d.scores[day],budget,false,true),b=solve(d.scores[day],budget,true,true);
 const prefix=day+'|'+budget+'|';
 for(const [m,v] of Object.entries(a.methods)){
  if(v.selected.length!==a.k||new Set(v.selected).size!==a.k)throw Error('Cardinality failure '+prefix+m);
  const p=maps[0].get(prefix+m),s=maps[1].get(prefix+m);
  if(p)check('pilot',v,p,prefix+m,'worst');if(s)check('exchange',v,s,prefix+m,'regret');
 }
 for(const [m,v] of Object.entries(b.methods)){const p=maps[2].get(prefix+m);if(p)check('bounded',v,p,prefix+m,'regret');}
 if(a.methods.CLRR.regret>a.methods.WeightedGrid.regret+1e-10)throw Error('Monotonicity failure');
 selectedCases++;
}
if(n!==1620||selectedCases!==90)throw Error('Incomplete checks '+n);
const report={date:new Date().toISOString(),dataset_sha256:d.sha256,cases:selectedCases,objective_checks:n,objective_matches:pass,max_absolute_regret_error:max,groups,pair_checks:pairChecks,pair_matches:pairMatch,step_checks:stepChecks,step_matches:stepMatch,errors,scope:'Same retrospective data; JS/Python parity only; no independent ground truth. MILP results displayed from original Python benchmark, not re-solved in browser.'};
fs.writeFileSync(path.join(__dirname,'clrr_dashboard_validation.json'),JSON.stringify(report,null,2));fs.writeFileSync(path.join(__dirname,'clrr_dashboard_validation.js'),'globalThis.CLRR_VALIDATION='+JSON.stringify(report)+';\n');
console.log(JSON.stringify(report,null,2));if(pass!==n)process.exitCode=1;
