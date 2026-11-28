from pathlib import Path
import json
p=Path(__file__).resolve().parents[1]
r=json.loads((p/'searches/deduplicated_records.json').read_text())
groups={k:[] for k in ['hydraulics','differentiable','drainage','gpu']}
for i,x in enumerate(r):
 inv=x.get('abstract_inverted_index') or {}; words={pos:word for word,positions in inv.items() for pos in positions}
 abstract=' '.join(words[pos] for pos in sorted(words))
 prov=x.get('_provenance',[])
 group='hydraulics' if 'S1' in prov else 'differentiable' if any(k in prov for k in ['S2','S3','S4']) else 'drainage' if any(k in prov for k in ['S5','S6','S7','S8','S9']) else 'gpu'
 groups[group].append({'record_id':f'OA{i+1:04}', 'title':x.get('display_name'),'doi':x.get('doi'),'year':x.get('publication_year'),'date':x.get('publication_date'),'type':x.get('type'),'language':x.get('language'),'is_retracted':x.get('is_retracted'),'abstract':abstract,'openalex_id':x['id'],'provenance':prov,'locations':x.get('locations'),'oa':x.get('open_access')})
for g,a in groups.items():(p/'working'/f'{g}_screening_input.json').write_text(json.dumps(a,indent=2)); print(g,len(a))
