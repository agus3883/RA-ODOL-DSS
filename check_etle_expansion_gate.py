"""Check expected monthly export files without reading outcomes. Local acquisition gate only."""
from pathlib import Path
import hashlib,json,zipfile,datetime as dt
P=Path(__file__).resolve().parents[2]; download=Path.home()/'Downloads'
windows=[('2026-09-01','2026-09-30'),('2026-10-01','2026-10-31'),('2026-11-01','2026-11-30')]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
files=[]
for start,end in windows:
 expected='Laporan_Pimpinan_ETLE_'+start+'_sd_'+end+'.xlsx'
 f=download/expected
 # ZIP directory only; do not parse or inspect November outcomes.
 item={'requested_start':start,'requested_end':end,'requested_days':(dt.date.fromisoformat(end)-dt.date.fromisoformat(start)).days+1,'expected_filename':expected,'exists':f.is_file()}
 if f.is_file():
  item.update(bytes=f.stat().st_size,sha256=sha(f))
  try:
   with zipfile.ZipFile(f) as z:item['xlsx_container_structure']=('xl/workbook.xml' in z.namelist() and '[Content_Types].xml' in z.namelist())
  except zipfile.BadZipFile:item['xlsx_container_structure']=False
 files.append(item)
r={'as_of':'2026-12-07','source_url':'https://dashboard.hubdat.kemenhub.go.id/dashboard/beranda','requested_days':sum(x['requested_days'] for x in files),'requested_monthly_files':files,'existing_development_export':'Laporan_Pimpinan_ETLE_2026-09-11_sd_2026-10-10.xlsx','v5_script_sha256':sha(P/'EXPERIMEN/code/etle_pivot_pilot_v5.py'),'v4_script_sha256':sha(P/'EXPERIMEN/code/etle_pivot_pilot_v4.py'),'frozen_protocol_sha256':sha(P/'EXPERIMEN/code/ETLE_V5_FROZEN_EVALUATION_PROTOCOL.md'),'actual_extended_period_verified':False,'new_test_outcomes_inspected':False,'new_model_fits':0,'gate':'HOLD until official coverage, time-availability, units, permissions and protocol confirmed','note':'Filename/header structure/hash checks only. A missing expected filename does not prove that Hubdat lacks data.'}
(P/'EXPERIMEN/logs/etle_v5_expansion_gate.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
print(json.dumps(r,indent=2))
