from pathlib import Path
from urllib.request import Request,urlopen
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import json,re,pypdfium2
P=Path(__file__).resolve().parents[1]; dest=P/'sources/gpu';dest.mkdir(exist_ok=True)
rows=json.loads((P/'working/gpu_screening_input.json').read_text())
exc={719:'Multilayer stratified-flow formulation outside surface flood focus',726:'Two-layer stratified flow rather than surface inundation',732:'Atmospheric dynamical core on sphere, not surface flood hydraulics',736:'Multilayer flow without demonstrated surface flood relevance',740:'Three-dimensional flow outside depth-averaged surface flood scope',746:'Dispersive nearshore scalar transport outside surface flood scope',747:'Atmospheric dynamical core on sphere',751:'Conference abstract rather than full research report',757:'Conference abstract rather than full research report',758:'Italian full research thesis outside English language criterion',759:'Japanese language research report outside English criterion',762:'Sediment-class erosion model without flood modelling/design objective',763:'Debris-flow rheology outside water inundation review focus',764:'Swash-zone wave tank rather than depth-averaged surface flood application',765:'Software release supporting context, not independent research report',772:'Software release linked to primary preprint OA0776',775:'Multilayer solute transport outside surface flood scope',778:'Erratum linked to original OA0699, not independent research experiment',780:'Spanish research report outside English criterion',783:'Conference abstract rather than full report',784:'Supplement to OA0773, linked report not independent study',785:'Dataset linked to main publication OA0770',787:'Indonesian research thesis outside English criterion',788:'Peer review comment rather than primary research report'}
dec=[]
for r in rows:
 n=int(r['record_id'][2:]);reason=exc.get(n)
 dec.append({'record_id':r['record_id'],'decision':'exclude' if reason else 'seek_fulltext','reason':reason or 'Potentially relevant primary shallow-water hydraulic numerical/GPU study; retain pending full text','basis':'title and available indexed abstract/type/language; author screening'})
(P/'working/gpu_screening_decisions.json').write_text(json.dumps(dec,indent=2))
def fetch(r):
 rid=r['record_id'];pdfs=list(dict.fromkeys(x.get('pdf_url') for x in (r.get('locations') or []) if x.get('pdf_url')))
 if r.get('oa',{}).get('oa_url','') and str(r['oa']['oa_url']).endswith('.pdf'):pdfs.append(r['oa']['oa_url'])
 attempts=[]
 for url in pdfs[:4]:
  try:
   with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 FloodOpt literature review'}),timeout=18) as f:b=f.read(25000000)
   if b[:5]!=b'%PDF-':attempts.append({'url':url,'status':'Response not PDF'});continue
   target=dest/f'{rid}.pdf';target.write_bytes(b)
   d=pypdfium2.PdfDocument(str(target));texts=[]
   for i,p in enumerate(d):
    t=p.get_textpage();texts.append(f'\n--- PDF PAGE {i+1} ---\n'+t.get_text_range());t.close();p.close()
   d.close();tp=target.with_suffix('.txt');tp.write_text('\n'.join(texts))
   attempts.append({'url':url,'status':'PDF retrieved','bytes':len(b)})
   return {'record_id':rid,'title':r['title'],'status':'retrieved_unassessed','path':str(target),'text_path':str(tp),'attempts':attempts,'date':datetime.now(timezone.utc).isoformat()}
  except Exception as e:attempts.append({'url':url,'status':str(e)})
 return {'record_id':rid,'title':r['title'],'status':'not_retrieved','attempts':attempts,'reason':'No accessible PDF from indexed repository links' if pdfs else 'No indexed direct PDF link; repository follow-up required','landing_urls':[x.get('landing_page_url') for x in r.get('locations',[]) if x.get('landing_page_url')],'date':datetime.now(timezone.utc).isoformat()}
selected=[r for r,d in zip(rows,dec) if d['decision']=='seek_fulltext']
with ThreadPoolExecutor(max_workers=10) as p:results=list(p.map(fetch,selected))
(P/'working/gpu_retrieval.json').write_text(json.dumps(results,indent=2));print('seek',len(selected),'retrieved',sum(x['status']=='retrieved_unassessed' for x in results))
