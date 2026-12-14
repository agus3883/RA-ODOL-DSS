"""Local-only dashboard data from the verified cohort; no raw IDs or vehicle attributes."""
from pathlib import Path
import json,csv,hashlib,collections
from docx import Document
P=Path(__file__).resolve().parents[2]
s=Path(__file__).with_name('jbi_conflict_regret_pilot.py')
exec(compile(s.read_text(encoding='utf-8-sig').split('rows=[];exact=[]')[0],str(s),'exec'))
D=P/'DASHBOARD';D.mkdir(exist_ok=True)
def read(n):
 with (R/n).open(encoding='utf-8-sig',newline='') as h:return list(csv.DictReader(h))
pilot=read('jbi_conflict_regret_daily.csv');search=read('clrr_final_search.csv');sens=read('clrr_final_sensitivity.csv');exact=read('clrr_final_milp.csv')
final=json.loads((L/'clrr_final_benchmark.json').read_text(encoding='utf-8'))
assert final['dataset_sha256']==m['sha256'] and len(groups)==30 and len(pilot)==720 and len(search)==270 and len(sens)==630 and len(exact)==90
title=Document(P/'MANUSCRIPT/RA_ODOL_DSS_CLRR_JOIV_2025_Author_Figures.docx').paragraphs[0].text
a={'title':title,'sha256':m['sha256'],'source':m['source_url'],'flow':dict(flow),'dates':sorted(groups),'scores':{k:groups[k] for k in sorted(groups)},'pilot':pilot,'search':search,'sensitivity':sens,'milp':exact,'benchmark':final}
audit=json.loads((L/'etle_jbi_reference_sensitivity_v3.json').read_text(encoding='utf-8'))
assert audit['dataset_sha256']==m['sha256']
a['referenceAudit']={'totals':audit['totals'],'overlap':audit['daily_equal_budget_sensitivity']}
(D/'clrr_local_data.js').write_text('globalThis.CLRR_DATA='+json.dumps(a,separators=(',',':'),ensure_ascii=True)+';\n',encoding='utf-8')
# Local artifacts must never enter the public repository.
ignore=D/'.gitignore'
ignore.write_text('clrr_local_data.js\nclrr_dashboard_validation.js\nclrr_dashboard_validation.json\n*.private.json\nbrowser_smoke_test.json\nbrowser_smoke_test.log\nbrowser_export_test.json\nCLRR_*.csv\n',encoding='utf-8')
print('LOCAL DATA READY',len(groups),flow['eligible'],len(pilot),len(search),len(sens),len(exact))
