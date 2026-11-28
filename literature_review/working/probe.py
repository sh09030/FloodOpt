import json
from urllib.request import urlopen
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
queries=[
 {"filter":"title.search:differentiable,title.search:flood"},
 {"filter":"title.search:local inertial"},
 {"filter":"title.search:urban drainage,title.search:optimization"},
 {"search":"differentiable flood"},
]
def one(q):
 try:
  with urlopen("https://api.openalex.org/works?"+urlencode({**q,"per-page":3}),timeout=25) as f:d=json.load(f)
  return q,d["meta"]["count"],[r["title"] for r in d["results"]]
 except Exception as e:return q,str(e)
with ThreadPoolExecutor(max_workers=4) as pool:
 for r in pool.map(one,queries):print(r)
