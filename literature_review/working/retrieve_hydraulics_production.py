from pathlib import Path
import urllib.request,urllib.parse,json,concurrent.futures,datetime,re,sys,logging
sys.path.insert(0,str(Path(__file__).parent/'hydraulics_deps'))
from pypdf import PdfReader
logging.getLogger('pypdf').setLevel(logging.ERROR)
b=Path('/Users/mac/Desktop/FYP/FloodOpt/literature_review');w=b/'working';s=b/'sources'
D=json.loads((w/'hydraulics_screening_input.json').read_text());dec={r['record_id']:r for r in json.loads((w/'hydraulics_screening_decisions.json').read_text())};log=[]
def get(r):
 rid=r['record_id'];out=dict(record_id=rid,title=r['title'],doi=r.get('doi'),attempts=[],status='not_retrieved',assessment_status='pending_retrieval',date='2026-11-19')
 if rid=='OA0001':
  out.update(status='retrieved_existing',assessment_status='assessed_in_existing_evidence',fulltext_path=str(s/'Water Resources Research - 2013 - Almeida - Applicability of the local inertial approximation of the shallow water.txt'));return out
 urls=[]
 for x in r['locations']:
  if x.get('pdf_url'):urls.append(x['pdf_url'].replace('http://eprints.whiterose','https://eprints.whiterose'))
 for x in r['locations']:
  if x.get('landing_page_url'):urls.append(x['landing_page_url'].replace('http://hdl.handle.net','https://hdl.handle.net'))
 urls=list(dict.fromkeys(urls)); urls.sort(key=lambda x:('wiley.com' in x or 'doi.org' in x))
 for u in urls:
  try:
   req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (academic literature review)'})
   z=urllib.request.urlopen(req,timeout=18); content=z.read(22000000);final=z.url;ts=datetime.datetime.now(datetime.timezone.utc).isoformat();a=dict(url=u,final_url=final,timestamp=ts,bytes=len(content),http_status=z.status)
   if content.startswith(b'%PDF'):
    p=s/(rid+'_hydraulics.pdf');p.write_bytes(content);reader=PdfReader(p);txt='\n'.join('\n=== PDF PAGE '+str(i+1)+' ===\n'+(pg.extract_text() or '') for i,pg in enumerate(reader.pages));p.with_suffix('.txt').write_text(txt);a['outcome']='fulltext_pdf_retrieved';out['attempts'].append(a);out.update(status='retrieved_unassessed',assessment_status='pending_fulltext_assessment',fulltext_path=str(p),text_path=str(p.with_suffix('.txt')),page_count=len(reader.pages));return out
   p=s/(rid+'_landing_'+str(len(out['attempts']))+'.html');p.write_bytes(content);a.update(outcome='html_landing_preserved_not_assumed_fulltext',path=str(p));out['attempts'].append(a)
   h=content.decode(errors='replace');links=re.findall(r'(?:href|content)=["\']([^"\']+(?:\.pdf|/download/)[^"\']*)',h,re.I)
   for v in links[:6]:
    v=urllib.parse.urljoin(final,v.replace('&amp;','&'))
    if v not in urls:urls.append(v)
   if len(urls)>20:urls=urls[:20]
  except Exception as e:out['attempts'].append(dict(url=u,timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),outcome='retrieval_failed',error=str(e)))
 out['assessment_status']='not_retrieved_full_report';return out
with concurrent.futures.ThreadPoolExecutor(max_workers=7) as pool:
 fs={pool.submit(get,r):r for r in D if dec[r['record_id']]['decision']=='seek_fulltext'}
 for f in concurrent.futures.as_completed(fs):
  try:r=f.result()
  except Exception as e:r=dict(record_id=fs[f]['record_id'],status='retrieval_error',error=str(e))
  log.append(r);(w/'hydraulics_production_retrieval.json').write_text(json.dumps(sorted(log,key=lambda a:a['record_id']),indent=2));print(r['record_id'],r['status'],flush=True)
