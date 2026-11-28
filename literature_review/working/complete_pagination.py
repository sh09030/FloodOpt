from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from datetime import datetime,timezone
import json
root=Path(__file__).resolve().parents[1]
logs=json.loads((root/'searches/search_log.json').read_text())
records=json.loads((root/'searches/identified_records.json').read_text())
for log in logs:
 total=log['pages'][0]['source_total']
 if log['retrieved']>=total: continue
 url='https://api.openalex.org/works?'+urlencode({'filter':f"title.search:{log['terms']},from_publication_date:2000-01-01,to_publication_date:2026-11-19",'per-page':200,'page':2})
 try:
  data=json.load(urlopen(url,timeout=40))
  (root/'searches'/f"{log['id']}_page2_basic.json").write_text(json.dumps(data))
  for r in data['results']:r['_search']=log['id']
  records+=data['results']
  log['retrieved']+=len(data['results'])
  log['pages'].append({'url':url,'timestamp_utc':datetime.now(timezone.utc).isoformat(),'records':len(data['results']),'source_total':data['meta']['count'],'note':'Basic pagination fallback after cursor 401'})
  print(log['id'],len(data['results']),log['retrieved'],total)
 except Exception as e:print(log['id'],str(e))
(root/'searches/search_log.json').write_text(json.dumps(logs,indent=2))
(root/'searches/identified_records.json').write_text(json.dumps(records))
seen={}
for r in records:
 key=(r.get('doi') or r['id']).lower().rstrip('/')
 seen.setdefault(key,r.copy());seen[key].setdefault('_provenance',[])
 seen[key]['_provenance'].append(r['_search'])
(root/'searches/deduplicated_records.json').write_text(json.dumps(list(seen.values())))
print('TOTAL',len(records),'UNIQUE',len(seen))
