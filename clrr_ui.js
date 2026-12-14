/* Offline research dashboard. All record-level scores stay on this computer. */
'use strict';
(function(){
const $=id=>document.getElementById(id),d=globalThis.CLRR_DATA,v=globalThis.CLRR_VALIDATION;
const fmt=n=>Number(n).toLocaleString('id-ID'),dec=(n,k=4)=>Number(n).toFixed(k),pct=n=>dec(100*n);
const names={JBI1:'JBI1',JBI2:'JBI2',Midpoint:'Midpoint',Lower:'Lower',Upper:'Upper',ConflictFirst:'Conflict-first',WeightedGrid:'Weighted Grid',CLRR:'Proposed CLRR',Full:'Unrestricted',Pareto:'Pareto pruning'};
const order=['JBI1','JBI2','Midpoint','Lower','Upper','ConflictFirst','WeightedGrid','CLRR','Full','Pareto'];
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
function element(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function metric(parent,title,value,caption,accent=false){const m=element('div',undefined,'metric'+(accent?' accent':''));m.append(element('span',title),element('strong',value),element('span',caption));$(parent).append(m);}
function row(parent,vals,cls=''){const tr=element('tr',undefined,cls);vals.forEach((x,i)=>tr.append(element('td',String(x),i?'num':'')));$(parent).append(tr);}
function clear(...ids){ids.forEach(id=>$(id).replaceChildren());}
let latest=null;
function init(){
 if(!d||!globalThis.CLRR||!v)throw Error('File data, engine atau laporan validasi tidak tersedia.');
 if(d.sha256!==v.dataset_sha256||d.flow.eligible!==69419||d.dates.length!==30||v.objective_matches!==v.objective_checks)throw Error('Provenance atau validasi tidak cocok.');
 $('paper').textContent=d.title;
 metric('overview','Record sumber',fmt(d.flow.input),'Ekspor Hubdat ETLE');
 metric('overview','Record eligible',fmt(d.flow.eligible),'Setelah audit',true);
 metric('overview','Dikeluarkan',fmt(d.flow.input-d.flow.eligible),'Di luar periode / tidak valid');
 metric('overview','Hari evaluasi',fmt(d.dates.length),'90 skenario hari-kapasitas');
 $('scope').textContent=d.dates[0]+' – '+d.dates.at(-1)+' | '+fmt(d.flow.outside_period)+' di luar periode; '+fmt(d.flow.missing)+' missing / nonfinite; '+fmt(d.flow.bounds)+' di luar batas audit.';
 const a=d.referenceAudit.totals;
 metric('conflicts','Dua JBI berbeda',fmt(a.jbi_disagreement),'Referensi administratif');
 metric('conflicts','Status aritmetis berubah',fmt(a.binary_sign_change),'Bukan label legal',true);
 metric('conflicts','Excess cocok JBI1',fmt(a.reported_excess_matches_jbi1),'Toleransi satu unit');
 metric('conflicts','Excess cocok JBI2',fmt(a.reported_excess_matches_jbi2),'Toleransi satu unit');
 d.referenceAudit.overlap.forEach(r=>row('overlap',[Math.round(r.budget_fraction*100)+'%',fmt(r.slots_each),fmt(r.shared_slots),fmt(r.replaced_slots),dec(r.overlap_pct,2)+'%']));
 d.dates.forEach(x=>{const o=element('option',x);o.value=x;$('day').append(o);});
 metric('validationMetrics','Objective parity',fmt(v.objective_matches)+'/'+fmt(v.objective_checks),'JavaScript vs Python',true);
 metric('validationMetrics','Pair count parity',fmt(v.pair_matches)+'/'+fmt(v.pair_checks),'Kontrol & sensitivitas');
 metric('validationMetrics','Swap parity',fmt(v.step_matches)+'/'+fmt(v.step_checks),'Matched exchange');
 metric('validationMetrics','Error maksimum',v.max_absolute_regret_error.toExponential(2),'Regret fraction');
 $('validationNote').textContent='90 kasus pada kohort yang sama. Bukti kesetaraan implementasi, bukan uji lapangan independen. '+v.scope;
 $('hash').textContent='Dataset SHA-256: '+d.sha256+' | Validasi: '+v.date;
}
function run(){
 const day=$('day').value,budget=Number($('budget').value),bounded=$('mode').value==='bounded',days=day==='all'?d.dates:[day];
 if(![.05,.1,.2].includes(budget)||days.some(x=>!d.scores[x]))throw Error('Pilihan tidak valid.');
 const t=performance.now(),results=[];
 for(const date of days){
  const r=globalThis.CLRR.solve(d.scores[date],budget,bounded,true);
  for(const m of order){const s=r.methods[m];if(s.selected.length!==r.k||new Set(s.selected).size!==r.k)throw Error('Kardinalitas tidak valid');}
  if(r.methods.CLRR.regret>r.methods.WeightedGrid.regret+1e-10)throw Error('Regret CLRR melebihi inisialisasi');
  results.push({date,...r});
 }
 const elapsed=performance.now()-t,summary=order.map(m=>({method:m,mean:mean(results.map(r=>r.methods[m].regret)),worst:Math.max(...results.map(r=>r.methods[m].regret)),pairs:results.reduce((s,r)=>s+(r.methods[m].pairs||0),0)}));
 const cl=summary.find(x=>x.method==='CLRR'),grid=summary.find(x=>x.method==='WeightedGrid'),n=results.reduce((s,r)=>s+r.n,0),k=results.reduce((s,r)=>s+r.k,0);
 const expected=(bounded?d.sensitivity:d.pilot).filter(r=>days.includes(r.date)&&Number(r.budget)===budget);
 const controls=bounded?[]:d.search.filter(r=>days.includes(r.date)&&Number(r.budget)===budget);
 const lookup=new Map(results.map(r=>[r.date,r]));
 const parity=[...expected,...controls].map(e=>Math.abs(lookup.get(e.date).methods[e.method].regret-Number(e.regret??e.worst)));
 if(!parity.length||Math.max(...parity)>1e-10)throw Error('Nilai objektif tidak sesuai benchmark Python');
 latest={day,budget,bounded,results,summary,n,k,checks:parity.length,elapsed};
 clear('runMetrics','bars','comparison','daily','selected','effMetrics','efficiency');
 metric('runMetrics','Record eligible',fmt(n),days.length+' hari');
 metric('runMetrics','Himpunan CLRR',fmt(k),'K = ceil(f × n) per hari',true);
 metric('runMetrics','Mean regret CLRR',pct(cl.mean)+'%','Semakin kecil semakin baik',true);
 metric('runMetrics','Perbaikan vs Grid',dec(100*(grid.mean-cl.mean))+' pp','Selisih absolut');
 const max=Math.max(...summary.map(x=>x.mean),1e-15);
 summary.forEach(x=>{
  const br=element('div',undefined,'barrow'),track=element('div',undefined,'track'),fill=element('div',undefined,'fill'+(x.method==='CLRR'?' gold':''));
  fill.style.width=100*x.mean/max+'%';track.append(fill);br.append(element('span',names[x.method]),track,element('span',pct(x.mean)+'%','chartvalue'));$('bars').append(br);
  row('comparison',[names[x.method],pct(x.mean),pct(x.worst),dec(100*(x.mean-cl.mean))],x.method==='CLRR'?'clrr':'');
 });
 results.forEach(r=>row('daily',[r.date,fmt(r.n),fmt(r.k),pct(r.methods.WeightedGrid.regret),pct(r.methods.CLRR.regret),fmt(r.methods.CLRR.steps),fmt(r.methods.CLRR.pairs)]));
 $('comparisonNote').textContent=(bounded?'Bounded severity s/(1+s): enam heuristik, Grid dan kontrol dihitung ulang; benchmark paper sensitivitas mencakup tujuh metode.':'Original severity: sepuluh metode/kontrol dihitung langsung.')+' '+fmt(parity.length)+' nilai objektif cocok dengan hasil Python untuk pilihan ini.';
 if(day!=='all'){
  const r=results[0];const selected=r.methods.CLRR.selected;selected.slice(0,100).forEach(i=>{let x=d.scores[day][i];if(bounded)x=x.map(z=>z/(1+z));row('selected',[day+' / '+(i+1),dec(x[0],6),dec(x[1],6)]);});
  $('selectionNote').textContent='Menampilkan '+Math.min(selected.length,100)+' dari '+fmt(selected.length)+' catatan terpilih. Ekspor memuat semua catatan terpilih tanpa identitas kendaraan.';
 }else $('selectionNote').textContent='Pilih satu tanggal untuk menampilkan himpunan anonim.';
 $('exportSelected').disabled=day==='all';$('export').disabled=false;
 const full=summary.find(x=>x.method==='Full'),pareto=summary.find(x=>x.method==='Pareto');
 metric('effMetrics','Pairs CLRR',fmt(cl.pairs),'Pencarian lokal',true);
 metric('effMetrics','Pairs unrestricted',fmt(full.pairs),'Semua kandidat');
 metric('effMetrics','Pairs Pareto',fmt(pareto.pairs),'Generic dominance');
 metric('effMetrics','Reduksi vs full',full.pairs?dec(100*(1-cl.pairs/full.pairs),3)+'%':'—','Jumlah pasangan');
 $('effScope').textContent='Pilihan aktif: '+(day==='all'?'30 hari':day)+' · '+Math.round(budget*100)+'% · '+(bounded?'bounded':'original')+' severity.';
 for(const m of ['CLRR','Full','Pareto']){
  const a=summary.find(x=>x.method===m),old=controls.filter(r=>r.method===m);
  row('efficiency',[names[m],fmt(a.pairs),pct(a.mean),old.length?dec(mean(old.map(r=>Number(r.median_ms))),3):'N/A'],m==='CLRR'?'clrr':'');
 }
 if(bounded)$('milp').textContent='Tidak ada MILP atau timing Python untuk skor bounded. Kontrol dan objective parity tetap tersedia.';
 else {
  const ex=d.milp.filter(r=>days.includes(r.date)&&Number(r.budget)===budget);
  const opt=ex.filter(r=>r.validated_optimal==='True').length,match=ex.filter(r=>r.clrr_matches==='True').length;
  $('milp').textContent='Benchmark MILP Python: '+opt+'/'+ex.length+' optimum numerik tervalidasi; CLRR cocok '+match+'/'+ex.length+'; gap batas maksimum '+dec(100*Math.max(...ex.map(r=>Number(r.clrr_gap_upper))),6)+' pp. Mean grid Python '+dec(mean(controls.filter(r=>r.method==='CLRR').map(r=>Number(r.grid_ms))),3)+' ms (di luar refinement).';
 }
 $('status').textContent='PASS — '+fmt(parity.length)+' nilai objektif cocok; '+results.length+' hari dihitung ulang ('+dec(elapsed,1)+' ms total browser, bukan benchmark paper).';
 $('status').className='good';document.body.dataset.runStatus='pass';document.body.dataset.checks=String(parity.length);
}
function csvDownload(name,rows){const s=rows.map(r=>r.map(x=>'"'+String(x).replace(/"/g,'""')+'"').join(',')).join('\r\n');const u=URL.createObjectURL(new Blob(['\ufeff'+s],{type:'text/csv;charset=utf-8'}));const a=element('a');a.href=u;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),3000);}
function exportAggregate(){if(!latest)return;const z=latest;const rows=[['date','budget','severity','method','eligible','slots','worst_regret_fraction','candidate_pairs','swaps','dataset_sha256']];for(const r of z.results)for(const m of order){const s=r.methods[m];rows.push([r.date,z.budget,z.bounded?'bounded':'original',m,r.n,r.k,s.regret,s.pairs??'',s.steps??'',d.sha256]);}csvDownload('CLRR_aggregate_'+z.day+'_'+Math.round(z.budget*100)+'pct.csv',rows);}
function exportSelected(){if(!latest||latest.day==='all')return;const z=latest,r=z.results[0];const rows=[['date','local_cohort_row','budget','severity','score_1','score_2']];for(const i of r.methods.CLRR.selected){let x=d.scores[z.day][i];if(z.bounded)x=x.map(a=>a/(1+a));rows.push([z.day,i+1,z.budget,z.bounded?'bounded':'original',...x]);}csvDownload('CLRR_anonymous_selection_'+z.day+'.csv',rows);}
function execute(){try{$('execute').disabled=true;run();}catch(e){latest=null;$('status').textContent='ERROR — '+e.message;$('status').className='warn';document.body.dataset.runStatus='fail';$('export').disabled=$('exportSelected').disabled=true;clear('runMetrics','bars','comparison','daily','selected','effMetrics','efficiency');$('milp').textContent='';}finally{$('execute').disabled=false;}}
try{
 init();$('execute').addEventListener('click',execute);$('export').addEventListener('click',exportAggregate);$('exportSelected').addEventListener('click',exportSelected);
 for(const id of ['day','budget','mode'])$(id).addEventListener('change',()=>{$('status').textContent='Pilihan berubah. Klik Jalankan CLRR.';$('status').className='';$('export').disabled=$('exportSelected').disabled=true;latest=null;});
 const q=new URLSearchParams(location.search);if(q.has('day')&&[...d.dates,'all'].includes(q.get('day')))$('day').value=q.get('day');if(['0.05','0.1','0.2'].includes(q.get('budget')))$('budget').value=q.get('budget');if(q.get('mode')==='bounded')$('mode').value='bounded';
 execute();
}catch(e){$('status').textContent='ERROR — '+e.message;document.body.dataset.runStatus='fail';$('execute').disabled=true;}
})();
