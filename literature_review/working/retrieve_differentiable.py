import json,pathlib,subprocess,concurrent.futures,datetime,re
p=pathlib.Path('.');w=p/'working';s=p/'sources';rows=json.loads((w/'differentiable_screening_input.json').read_text());dec=json.loads((w/'differentiable_screening_decisions.json').read_text());ids={x['record_id'] for x in dec if x['decision']=='seek_fulltext'}
existing={'OA0210':'Guo-Leitao-2025-highlighted-drainage-future-work.txt','OA0239':'DiffSWE2026.pdf','OA0247':'Inuanda_2026_annotated.txt','OA0325':'Hydrograd2026.pdf'}
def retrieve(r):
 id=r['record_id'];out=dict(record_id=id,title=r['title'],doi=r['doi'],attempts=[],status='not_retrieved',full_read=False)
 if id in existing:out.update(status='existing_fulltext_read',path=str((s/existing[id]).resolve()),full_read=True);return out
 urls=[]
 for u in [r['oa']['oa_url']]+[y['pdf_url'] for y in r['locations']]+[r['doi']]+[y['landing_page_url'] for y in r['locations']]:
  if u and u not in urls:urls.append(u)
 for j,u in enumerate(urls):
  if 'hal.science/' in u and not u.endswith('/document'):u=u+'/document'
  path=w/f'retrieval_{id}_{j}.bin';date=datetime.datetime.now(datetime.timezone.utc).isoformat()
  try:
   c=subprocess.run(['curl','-L','--max-time','18','--connect-timeout','8','-sS','-A','Mozilla/5.0','-w','%{http_code}|%{url_effective}|%{content_type}','-o',str(path),u],capture_output=True,text=True,timeout=21)
   parts=c.stdout.split('|');b=path.read_bytes() if path.exists() else b'';a=dict(timestamp_utc=date,url=u,http_status=parts[0] if parts else None,final_url=parts[1] if len(parts)>1 else None,content_type=parts[2] if len(parts)>2 else None,bytes=len(b),curl_exit=c.returncode,error=c.stderr[:300]);out['attempts'].append(a)
   if b.startswith(b'%PDF'):
    dest=s/(id+'.pdf');dest.write_bytes(b);path.unlink();out.update(status='retrieved_pdf_unassessed',path=str(dest.resolve()));break
   if b and parts and parts[0]=='200':
    dest=s/(id+f'_landing_{j}.html');dest.write_bytes(b);out.setdefault('html_paths',[]).append(str(dest.resolve()));out['status']='landing_or_html_retrieved_unassessed'
   if path.exists():path.unlink()
  except Exception as e:out['attempts'].append(dict(timestamp_utc=date,url=u,error=str(e)))
 return out
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 res=list(ex.map(retrieve,[r for r in rows if r['record_id'] in ids]))
(w/'differentiable_retrieval_log.json').write_text(json.dumps(res,indent=2,ensure_ascii=False))
print('\n'.join(x['record_id']+' '+x['status'] for x in res))
