"""Headless Chrome smoke tests of the actual offline dashboard; local aggregate outputs only."""
from pathlib import Path
import subprocess,tempfile,re,json,datetime,os
from html.parser import HTMLParser
D=Path(__file__).resolve().parent
chrome=Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
if not chrome.exists():raise SystemExit('Chrome unavailable')
class Parse(HTMLParser):
 def __init__(self):super().__init__();self.body={};self.ids={};self.target=None;self.depth=0
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='body':self.body=a
  if self.target is None and a.get('id') in ('status','runMetrics','milp','comparisonNote'):self.target=a['id'];self.depth=1;self.ids[self.target]=''
  elif self.target is not None and tag not in ('br','input','img','meta','link','hr'):self.depth+=1
 def handle_endtag(self,tag):
  if self.target is not None:
   self.depth-=1
   if self.depth==0:self.target=None
 def handle_data(self,s):
  if self.target is not None:self.ids[self.target]+=s+' '
cases=[('all_10pct','?day=all&budget=0.1',330,('6.954','0.2977%')),('daily_5pct','?day=2026-09-11&budget=0.05',11,('91','1.818')),('bounded_20pct','?day=all&budget=0.2&mode=bounded',210,('13.896','0.3041%'))]
report=[]
for label,q,count,expected in cases:
 with tempfile.TemporaryDirectory(prefix='clrr_chrome_') as tmp:
  args=[str(chrome),'--headless=new','--disable-gpu','--no-first-run','--disable-background-networking','--disable-extensions','--user-data-dir='+tmp,'--dump-dom',D.joinpath('index.html').as_uri()+q]
  r=subprocess.run(args,capture_output=True,timeout=45)
  p=Parse();p.feed(r.stdout.decode('utf-8',errors='replace'))
  result={'case':label,'status':p.ids.get('status'),'checks':p.body.get('data-checks'),'metric_text':p.ids.get('runMetrics')}
  result['pass']=r.returncode==0 and p.body.get('data-run-status')=='pass' and p.body.get('data-checks')==str(count) and all(x in p.ids.get('runMetrics','') for x in expected)
  report.append(result);print(label,result['pass'],result['status'],flush=True)
  if not result['pass']:print(r.stderr.decode('utf-8',errors='replace')[-1200:],flush=True)
out={'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'tests':report,'passed':sum(r['pass'] for r in report),'total':len(report),'scope':'Browser startup, query selections, recomputed metrics and Python parity; not human usability or field validation.'}
(D/'browser_smoke_test.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf-8')
if out['passed']!=out['total']:raise SystemExit(1)
