import requests, pathlib, json, concurrent.futures
from bs4 import BeautifulSoup
from pypdf import PdfReader
B=pathlib.Path('/Users/mac/Desktop/FYP/FloodOpt/literature_review/sources/drainage')
urls={
'pathirana2011':'https://hess.copernicus.org/articles/15/2747/2011/hess-15-2747-2011.pdf',
'adeogun2015':'https://www.tandfonline.com/doi/full/10.1016/j.wsj.2015.12.001',
'barreiro2023':'https://www.mdpi.com/2071-1050/15/1/707',
'martinez2021':'https://www.mdpi.com/2306-5338/8/3/110',
'sun2022':'https://www.mdpi.com/2073-4441/14/19/2986',
'cui2025':'https://www.mdpi.com/2073-4441/17/2/154',
'dong2021':'https://www.mdpi.com/1660-4601/18/14/7586',
'oh2023':'https://d197for5662m48.cloudfront.net/documents/publicationstatus/93562/preprint_pdf/8af9f45ff4a3cf059e7262fa631d4549.pdf',
'zhang2026':'https://scholars.cityu.edu.hk/en/publications/differentiable-neural-network-based-models-enable-gradient-based-/',
'ibebuchi2026':'https://link.springer.com/article/10.1007/s10669-026-10153-3',
'park2026':'https://www.mdpi.com/2073-4441/18/22/2859',
'zhou2024':'https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2023WR036495'}
def get(k,u):
 try:
  r=requests.get(u,timeout=50); typ='pdf' if r.content[:4]==b'%PDF' else 'html'; (B/f'{k}.{typ}').write_bytes(r.content)
  if typ=='pdf':
   p=PdfReader(B/f'{k}.pdf'); t='\n'.join(f'\n=== PDF PAGE {i+1} ===\n'+(p.extract_text() or '') for i,p in enumerate(p.pages))
  else:
   s=BeautifulSoup(r.text,'html.parser'); [x.decompose() for x in s(['script','style','nav','footer'])]; t=s.get_text('\n',strip=True)
  (B/f'{k}.txt').write_text(t)
  return dict(id=k,url=u,status=r.status_code,length=len(t),type=typ)
 except Exception as e:return dict(id=k,url=u,error=str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: a=list(ex.map(lambda kv:get(*kv),urls.items()))
(B/'fetch_status.json').write_text(json.dumps(a,indent=2)); print(json.dumps(a,indent=2))
