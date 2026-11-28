import json,pathlib,requests,concurrent.futures,time,hashlib,re
from bs4 import BeautifulSoup
from pypdf import PdfReader
B=pathlib.Path('/Users/mac/Desktop/FYP/FloodOpt/literature_review');D=B/'sources/drainage_production';D.mkdir(exist_ok=True)
rows=json.loads((B/'working/drainage_screening_input.json').read_text()); decisions={r['record_id']:r for r in json.loads((B/'working/drainage_screening_decisions.json').read_text())}; old=json.loads((B/'working/drainage_evidence.json').read_text())
existing={r['doi'].lower().replace('https://doi.org/',''):r for r in old['records']}
def get(r):
 id=r['record_id']; doi=(r.get('doi') or '').lower().replace('https://doi.org/','');o=dict(record_id=id,title=r['title'],doi=r.get('doi'),attempts=[],assessment_status='not_assessed')
 if doi in existing and existing[doi].get('fulltext_status')=='retrieved':o.update(retrieval_status='existing_fulltext',source_file=existing[doi]['source_file'],assessment_status='assessed_preliminary_evidence',evidence_id=existing[doi]['id']);return o
 urls=[]
 for loc in r.get('locations',[]):
  if loc.get('pdf_url'):urls.append(loc['pdf_url'])
 if r.get('oa',{}).get('oa_url'):urls.append(r['oa']['oa_url'])
 for loc in r.get('locations',[]):
  if loc.get('is_oa') and loc.get('landing_page_url'):urls.append(loc['landing_page_url'])
 if r.get('doi'):urls.append(r['doi'])
 urls=list(dict.fromkeys(urls))[:3]
 for u in urls:
  at=dict(url=u,timestamp=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
  try:
   res=requests.get(u,timeout=(7,15),headers={'User-Agent':'FloodOptAcademicReview/1.0'},stream=True);at.update(http_status=res.status_code,final_url=res.url)
   if res.status_code!=200:o['attempts'].append(at);continue
   content=b''
   for chunk in res.iter_content(65536):
    content+=chunk
    if len(content)>30_000_000:raise ValueError('exceeds30MB')
   pdf=content.startswith(b'%PDF');ext='pdf' if pdf else 'html';p=D/f'{id}.{ext}';p.write_bytes(content);at.update(bytes=len(content),sha256=hashlib.sha256(content).hexdigest(),file=str(p))
   if pdf:
    reader=PdfReader(p);txt='\n'.join(f'\n=== PDF PAGE {i+1} ===\n'+(page.extract_text() or '') for i,page in enumerate(reader.pages));at['pages']=len(reader.pages);at['text_length']=len(txt);(D/f'{id}.txt').write_text(txt);o['retrieval_status']='pdf_retrieved_unread';o['source_file']=str(p);o['text_file']=str(D/f'{id}.txt');o['attempts'].append(at);return o
   soup=BeautifulSoup(content,'html.parser');[x.decompose() for x in soup(['script','style','nav','footer'])];txt=soup.get_text('\n',strip=True);(D/f'{id}.txt').write_text(txt);at['text_length']=len(txt)
   if len(txt)>14000 and not re.search('checking your browser|enable javascript and cookies|access denied|just a moment',txt[:1500],re.I):o['retrieval_status']='html_retrieved_fulltext_unverified';o['source_file']=str(p);o['text_file']=str(D/f'{id}.txt');o['attempts'].append(at);return o
   at['result']='landing_page_or_block_not_fulltext';o['attempts'].append(at)
  except Exception as e:at['error']=str(e)[:600];o['attempts'].append(at)
 o['retrieval_status']='not_retrieved';return o
selected=[r for r in rows if decisions[r['record_id']]['decision']=='seek_fulltext']
out=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
 futures={ex.submit(get,r):r for r in selected}
 for f in concurrent.futures.as_completed(futures):
  try:o=f.result()
  except Exception as e:o={'record_id':futures[f]['record_id'],'retrieval_status':'retrieval_error','error':str(e)}
  out.append(o)
  (B/'working/drainage_retrieval_status.json').write_text(json.dumps(sorted(out,key=lambda x:x['record_id']),indent=2,ensure_ascii=False))
  if len(out)%20==0:print('completed',len(out),'/',len(selected),flush=True)
from collections import Counter
print(Counter(x['retrieval_status'] for x in out),flush=True)
