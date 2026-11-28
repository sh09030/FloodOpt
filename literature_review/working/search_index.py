from urllib.request import urlopen,Request
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
import json,time

ROOT=Path(__file__).resolve().parents[1]
QUERIES=[
 ("S1","local inertial","Hydraulic approximation"),
 ("S2","differentiable flood","Differentiable flood methods"),
 ("S3","automatic differentiation hydraulic","AD in hydraulics"),
 ("S4","adjoint shallow water","Adjoint hydraulics"),
 ("S5","urban drainage optimization","Drainage optimization"),
 ("S6","sustainable drainage optimization","SuDS design"),
 ("S7","urban drainage control","Drainage operation"),
 ("S8","coupled sewer surface flooding","Surface sewer interaction"),
 ("S9","flood surrogate optimization","Surrogate design"),
 ("S10","shallow water GPU","Computational hydraulic efficiency"),
]
def search(item):
 sid,term,theme=item
 cursor="*";pages=[];records=[]
 for i in range(15):
  params={"filter":f"title.search:{term},from_publication_date:2000-01-01,to_publication_date:2026-11-19",
          "per-page":200,"cursor":cursor}
  url="https://api.openalex.org/works?"+urlencode(params)
  try:
   with urlopen(Request(url,headers={"User-Agent":"FloodOptAcademicReview/1.0"}),timeout=45) as f:d=json.load(f)
  except Exception as e:
   pages.append({"url":url,"error":str(e)});break
  (ROOT/"searches"/f"{sid}_page{i+1}.json").write_text(json.dumps(d))
  pages.append({"url":url,"timestamp_utc":datetime.now(timezone.utc).isoformat(),"records":len(d["results"]),"source_total":d["meta"]["count"]})
  records.extend(d["results"])
  cursor=d["meta"].get("next_cursor")
  if not d["results"] or not cursor or len(records)>=d["meta"]["count"]:break
 for r in records:r["_search"]=sid
 log={"id":sid,"terms":term,"theme":theme,"field":"title.search (stemmed)","pages":pages,"retrieved":len(records),"page_limit":15}
 print(sid,len(records),flush=True)
 return log,records

if __name__=="__main__":
 logs=[];records=[]
 with ThreadPoolExecutor(max_workers=4) as p:
  for log,data in p.map(search,QUERIES):logs.append(log);records+=data
 (ROOT/"searches"/"search_log.json").write_text(json.dumps(logs,indent=2))
 (ROOT/"searches"/"identified_records.json").write_text(json.dumps(records))
 seen={}
 for r in records:
  key=(r.get("doi") or r["id"]).lower().rstrip("/")
  seen.setdefault(key,r.copy())
  seen[key].setdefault("_provenance",[])
  seen[key]["_provenance"].append(r["_search"])
 (ROOT/"searches"/"deduplicated_records.json").write_text(json.dumps(list(seen.values())))
 print("TOTAL",len(records),"UNIQUE",len(seen),flush=True)
