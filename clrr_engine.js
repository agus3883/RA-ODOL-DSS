/* CLRR — deterministic implementation of the paper's two-scenario objective. */
(function(root){
'use strict';
function top(v,k){return Array.from(v.keys()).sort((a,b)=>v[b]-v[a]||a-b).slice(0,k);}
function sum(x,ix,j){let z=0;for(const i of ix)z+=x[i][j];return z;}
function reg(x,ix,o){return Math.max(0,1-sum(x,ix,0)/o[0],1-sum(x,ix,1)/o[1]);}
function skyline(q,ids,sign){
 const sorted=ids.slice().sort((a,b)=>sign*(q[b][0]-q[a][0])||sign*(q[b][1]-q[a][1])||a-b);
 let prev=-Infinity;return sorted.filter(i=>{let z=sign*q[i][1];if(z>prev){prev=z;return true;}return false;});
}
function refine(x,q,o,g,mode){
 let chosen=new Uint8Array(x.length);g.forEach(i=>chosen[i]=1);
 let pairs=0,steps=0;
 for(let t=0;t<20;t++){
  let s=[],u=[];for(let i=0;i<x.length;i++)(chosen[i]?s:u).push(i);
  let A=s,B=u;
  if(mode==='CLRR'){
   A=s.filter(i=>x[i][0]!==x[i][1]);B=u.filter(i=>x[i][0]!==x[i][1]);
   let a=-1,b=-1;for(const i of s)if(x[i][0]===x[i][1]&&(a<0||x[i][0]<x[a][0]))a=i;
   for(const i of u)if(x[i][0]===x[i][1]&&(b<0||x[i][0]>x[b][0]))b=i;
   if(a>=0)A.push(a);if(b>=0)B.push(b);
  }else if(mode==='Pareto'){A=skyline(q,s,-1);B=skyline(q,u,1);}
  if(!A.length||!B.length)break;
  let r0=1-sum(q,s,0),r1=1-sum(q,s,1),best=Infinity,aa=-1,bb=-1;
  pairs+=A.length*B.length;
  for(const a of A)for(const b of B){
   let v=Math.max(r0+q[a][0]-q[b][0],r1+q[a][1]-q[b][1]);
   if(v<best){best=v;aa=a;bb=b;}
  }
  if(best>=Math.max(r0,r1)-1e-12)break;
  chosen[aa]=0;chosen[bb]=1;steps++;
 }
 const selected=Array.from(chosen.keys()).filter(i=>chosen[i]);return {selected,regret:reg(x,selected,o),pairs,steps};
}
function solve(scores,budget,bounded=false,controls=false){
 if(![.05,.1,.2].includes(budget)||!Array.isArray(scores)||scores.length<2)throw Error('Invalid cohort or budget');
 if(scores.some(a=>!Array.isArray(a)||a.length!==2||a.some(v=>!Number.isFinite(v)||v<0)))throw Error('Invalid score');
 const x=bounded?scores.map(a=>a.map(v=>v/(1+v))):scores;
 const n=x.length,k=Math.ceil(n*budget);
 const o=[0,1].map(j=>sum(x,top(x.map(a=>a[j]),k),j));
 if(o.some(v=>v<=0))throw Error('Zero oracle denominator: outside tested protocol');
 const q=x.map(a=>[a[0]/o[0],a[1]/o[1]]);
 const ranks={JBI1:q.map(a=>a[0]),JBI2:q.map(a=>a[1]),Midpoint:q.map(a=>(a[0]+a[1])/2),Lower:q.map(a=>Math.min(...a)),Upper:q.map(a=>Math.max(...a)),ConflictFirst:x.map(a=>Math.abs(a[0]-a[1]))};
 const methods={};for(const [m,v] of Object.entries(ranks)){let selected=top(v,k);methods[m]={selected,regret:reg(x,selected,o)};}
 let g=null,best=Infinity;
 for(let a=0;a<=20;a++){const w=a*.05,ix=top(q.map(z=>w*z[0]+(1-w)*z[1]),k),v=reg(x,ix,o);if(v<best){g=ix;best=v;}}
 methods.WeightedGrid={selected:g,regret:best};methods.CLRR=refine(x,q,o,g,'CLRR');
 if(controls){methods.Full=refine(x,q,o,g,'Full');methods.Pareto=refine(x,q,o,g,'Pareto');}
 return {n,k,o,methods};
}
const api={solve};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.CLRR=api;
})(typeof globalThis!=='undefined'?globalThis:this);
