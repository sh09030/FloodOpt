from pathlib import Path
import json,urllib.request,concurrent.futures,sys,datetime
sys.path.insert(0,str(Path(__file__).parent/'hydraulics_deps'));from pypdf import PdfReader
b=Path('/Users/mac/Desktop/FYP/FloodOpt/literature_review');w=b/'working';s=b/'sources';D=json.loads((w/'hydraulics_production_retrieval.json').read_text());by={r['record_id']:r for r in D}
candidates={'OA0004':['https://api.figshare.com/v2/articles/29714843'],'OA0005':['https://research-information.bris.ac.uk/ws/files/273185241/Sridharan_et_al_author_accepted.pdf'],'OA0028':['https://research-information.bris.ac.uk/ws/files/232106258/Sridharan_et_al_WRR_2020.pdf'],'OA0020':['https://hydro.iis.u-tokyo.ac.jp/~yamadai/cama-flood/Yamazaki_et_al_2013_WRR.pdf'],'OA0058':['https://assets-eu.researchsquare.com/files/rs-7160953/v1/rs-7160953.pdf']}
def get(kv):
 rid,urls=kv;r=by[rid]
 for u in urls:
  try:
   z=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20);d=z.read(22000000);a=dict(url=u,final_url=z.url,timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),http_status=z.status,bytes=len(d))
   if 'api.figshare' in u:
    p=s/(rid+'_figshare_metadata.json');p.write_bytes(d);j=json.loads(d);a.update(outcome='repository_file_metadata',path=str(p));r['attempts'].append(a);urls.extend(x['download_url'] for x in j.get('files',[]));continue
   if d.startswith(b'%PDF'):
    p=s/(rid+'_hydraulics.pdf');p.write_bytes(d);rr=PdfReader(p);t='\n'.join('\n=== PDF PAGE '+str(i+1)+' ===\n'+(x.extract_text() or '') for i,x in enumerate(rr.pages));p.with_suffix('.txt').write_text(t);a['outcome']='fulltext_pdf_retrieved';r['attempts'].append(a);r.update(status='retrieved_unassessed',assessment_status='pending_fulltext_assessment',fulltext_path=str(p),text_path=str(p.with_suffix('.txt')),page_count=len(rr.pages));return rid,r
   a['outcome']='non_pdf_response';r['attempts'].append(a)
  except Exception as e:r['attempts'].append(dict(url=u,timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),outcome='retrieval_failed',error=str(e)))
 return rid,r
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as p:
 for rid,r in p.map(get,candidates.items()):by[rid]=r;print(rid,r['status'])
for rid in ['OA0021','OA0046']:
 r=by[rid]
 for key in ['fulltext_path','text_path']:
  if key in r:
   p=Path(r.pop(key));q=p.with_name(p.stem+'_NONREPORT'+p.suffix);p.rename(q);r['nonreport_'+key]=str(q)
 r.update(status='not_retrieved',assessment_status='not_retrieved_full_report',retrieval_quality_note='Downloaded linked PDF is terms/guidelines, not the requested report; excluded from full-report retrieval count.')
(w/'hydraulics_production_retrieval.json').write_text(json.dumps(list(by.values()),indent=2))
