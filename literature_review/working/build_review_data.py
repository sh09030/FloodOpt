from pathlib import Path
import json,csv,re,collections,hashlib
P=Path(__file__).resolve().parents[1];W=P/'working';O=P/'output';O.mkdir(exist_ok=True)
def norm(s):return re.sub(r'^https?://(?:dx\.)?doi.org/','',str(s or '').strip()).lower().rstrip('/')
def load(fn):return json.loads((W/fn).read_text())
raw=json.loads((P/'searches/deduplicated_records.json').read_text());records={f'OA{i+1:04}':r for i,r in enumerate(raw)}
decisions={}
for g in ['hydraulics','differentiable','drainage','gpu']:
 for d in load(g+'_screening_decisions.json'):d['domain']=g;decisions[d['record_id']]=d
assert len(decisions)==850
core=[]
for g in ['hydraulics','differentiable','drainage']:
 a=load(g+'_evidence.json');a=a.get('studies',a.get('records',[]))
 for r in a:
  x=r.copy();x['domain']=g;x['doi']=norm(x.get('doi'));x['read']=bool(x.get('full_read',False)) if g!='drainage' else x.get('fulltext_status')=='retrieved'
  core.append(x)
core += load("additional_assessed.json")
merged={}
for r in core:
 k=r['doi'] or r['title'].lower();merged.setdefault(k,r)
core=list(merged.values());(W/'normalized_core.json').write_text(json.dumps(core,indent=2,ensure_ascii=False))
retrieval={}
for fn in ['hydraulics_production_retrieval.json','differentiable_retrieval_log.json','drainage_retrieval_status.json','gpu_retrieval.json']:
 for r in load(fn):retrieval[r['record_id']]=r
core_bydoi={r['doi']:r for r in core}
rows=[]
for rid,r in records.items():
 d=decisions[rid];q=retrieval.get(rid,{});c=core_bydoi.get(norm(r.get('doi')))
 status=q.get('retrieval_status') or q.get('status') or ('not_sought_screen_exclusion' if d['decision']=='exclude' else 'not_attempted')
 assessment='assessed_detailed' if c and c['read'] else 'excluded_at_screening' if d['decision']=='exclude' else 'awaiting_eligibility_or_appraisal'
 if assessment=='awaiting_eligibility_or_appraisal':
  if status=='not_retrieved':assessment='report_not_retrieved' if q.get('attempts') else 'retrieval_route_incomplete'
  elif 'html' in status or 'landing' in status:assessment='fulltext_identity_unverified'
 if rid in ['OA0022','OA0029','OA0290','OA0292']:assessment='excluded_fulltext_language'
 if rid in ['OA0212','OA0291']:assessment='invalid_file_not_retrieved'
 if rid=='OA0245':assessment='excluded_fulltext_scope'
 if rid=='OA0730':assessment='excluded_fulltext_report_type' 
 rows.append({'record_id':rid,'domain':d['domain'],'title':r.get('display_name',''),'doi':norm(r.get('doi')),'date':r.get('publication_date'),'type':r.get('type'),'language':r.get('language'),'provenance':';'.join(r.get('_provenance',[])),'screen_decision':d['decision'],'screen_reason':d['reason'],'retrieval_status':status,'assessment_status':assessment,'core_study_id':c['id'] if c else '', 'local_path':q.get('text_file') or q.get('text_path') or q.get('fulltext_path') or q.get('path') or ''})
def csvwrite(fn,items):
 with (O/fn).open('w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(items[0]));wr.writeheader();wr.writerows(items)
reasons={'excluded_fulltext_language':'Research body is Japanese; English abstract/title does not satisfy English-report criterion','excluded_fulltext_scope':'Lumped hybrid rainfall-runoff/routing forecast without surface inundation or drainage design/control evaluation','excluded_fulltext_report_type':'Two-page proposed GPU method without an evaluated research result in the retrieved report','invalid_file_not_retrieved':'Downloaded file truncated/corrupt; not treated as usable fulltext'}
for r in rows:r['assessment_reason']=reasons.get(r['assessment_status'],'')
csvwrite('screening_register.csv',rows)
csvwrite('fulltext_exclusions.csv',[r for r in rows if r['assessment_status'].startswith('excluded_fulltext')])
supp=[]
indexeddoi={norm(r.get('doi')) for r in raw}
for c in core:
 if c['doi'] not in indexeddoi:supp.append({'record_id':'SUP'+str(len(supp)+1).zfill(3),'study_id':c['id'],'title':c['title'],'doi':c['doi'],'domain':c['domain'],'status':'assessed_detailed' if c['read'] else 'not_retrieved_or_not_assessed','identification':'supplied project paper or targeted primary/repository/citation search; see domain search log'})
csvwrite('supplementary_register.csv',supp)
csvwrite('assessment_backlog.csv',[r for r in rows if r['screen_decision']=='seek_fulltext' and r['assessment_status']!='assessed_detailed' and not r['assessment_status'].startswith('excluded')])
log=json.loads((P/'searches/search_log.json').read_text());stats={'indexed_appearances':883,'indexed_unique':850,'duplicates_removed':33,'screen_excluded':sum(r['screen_decision']=='exclude' for r in rows),'screen_seek':sum(r['screen_decision']=='seek_fulltext' for r in rows),'core_unique':len(core),'core_detailed_assessed':sum(c['read'] for c in core),'supplementary_unique':len(supp),'indexed_detailed_assessed':sum(r['assessment_status']=='assessed_detailed' for r in rows),'pending_indexed':sum(r['assessment_status']=='awaiting_eligibility_or_appraisal' for r in rows),'search_queries':len(log),'unresolved_indexed_total':sum(r['screen_decision']=='seek_fulltext' and r['assessment_status']!='assessed_detailed' and not r['assessment_status'].startswith('excluded') for r in rows),'per_domain':dict(collections.Counter(r['domain'] for r in rows)), 'assessment_states':dict(collections.Counter(r['assessment_status'] for r in rows))}
(O/'selection_counts.json').write_text(json.dumps(stats,indent=2));print(stats)
# Complete machine-readable evidence, preserved without claiming additional assessments
(O/'evidence_matrix.json').write_text(json.dumps(core,ensure_ascii=False,indent=2))
evidence=[]
for r in core:
 evidence.append({'study_id':r['id'],'domain':r['domain'],'title':r['title'],'year':r['year'],'doi':r['doi'],'status':'detailed fulltext assessment' if r['read'] else 'access-limited context/candidate','method':r.get('methods') or r.get('method',''),'findings':json.dumps(r.get('findings',''),ensure_ascii=False) if isinstance(r.get('findings'),list) else r.get('findings',''),'limitations':json.dumps(r.get('limitations',''),ensure_ascii=False) if isinstance(r.get('limitations'),list) else r.get('limitations',''),'locators':'; '.join(r.get('exact_locators') or r.get('evidence_locators') or []),'appraisal':json.dumps(r.get('engineering_appraisal') or r.get('appraisal') or r.get('critical_appraisal') or '',ensure_ascii=False)})
csvwrite('evidence_matrix.csv',evidence)
with (O/'references.bib').open('w') as f:
 for r in core:
  authors=' and '.join(r.get('authors',[])); title=r['title'].replace('{','').replace('}','')
  f.write('@misc{'+r['id']+',\n title={'+title+'},\n author={'+authors+'},\n year={'+str(r['year'])+'},\n doi={'+r['doi']+'},\n url={https://doi.org/'+r['doi']+'}\n}\n\n')
