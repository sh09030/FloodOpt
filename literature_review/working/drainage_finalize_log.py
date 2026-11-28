import json,re,pathlib
B=pathlib.Path('/Users/mac/Desktop/FYP/FloodOpt/literature_review'); p=B/'working/drainage_search_log.json'
logs=json.loads(p.read_text())
extra=[
 ['"125188" drainage neural Liu','"stormwater" "real-time control" "hess" optimization','"Model predictive control of stormwater basins" pdf'],
 ['"Differentiable neural network-based models enable" authors','"10.1016/j.watres.2025.125188" pdf','"Optimizing Green-Gray Infrastructure for Non-Point Source" mdpi']
]
additional_candidates=[
 {'title':'Differentiable neural network-based models enable gradient-based optimization for model predictive control of urban drainage networks','url':'https://www.sciencedirect.com/science/article/pii/S0043135425020913'},
 {'title':'Model predictive control of stormwater basins coupled with real-time data assimilation enhances flood and pollution control under uncertainty','url':'https://www.sciencedirect.com/science/article/pii/S0043135423002609'},
 {'title':'Model predictive control of stormwater basins coupled with real-time data assimilation enhances flood and pollution control under uncertainty (preprint)','url':'https://d197for5662m48.cloudfront.net/documents/publicationstatus/93562/preprint_pdf/8af9f45ff4a3cf059e7262fa631d4549.pdf'},
 {'title':'Integrating Model Predictive Control With Stormwater System Design: A Cost-Effective Method of Urban Flood Risk Mitigation During Heavy Rainfall','url':'https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2023WR036495'},
 {'title':'Optimizing Green-Gray Infrastructure for Non-Point Source Pollution Control under Future Uncertainties','url':'https://www.mdpi.com/1660-4601/18/14/7586'},
 {'title':'Real-time Regulation of Detention Ponds via Feedback','url':'https://par.nsf.gov/servlets/purl/10538689'},
 {'title':'Multi-objective optimization for combined quality–quantity urban runoff control','url':'https://hess.copernicus.org/articles/16/4531/2012/'},
 {'title':'Differentiable neural network-based models enable gradient-based optimization for model predictive control of urban drainage networks - CityUHK Scholars','url':'https://scholars.cityu.edu.hk/en/publications/differentiable-neural-network-based-models-enable-gradient-based-/'},
 {'title':'SWMM_GNN_Repository_Paper_version','url':'https://research-software-directory.org/software/4tu-swmm-gnn-repository-paper-version'},
 {'title':'GNN-UDS','url':'https://github.com/Zhiyu014/GNN-UDS'}
]
for x in logs:
 s=x.get('result',''); x['candidate_results']=[{'title':m.group(1).strip(),'url':m.group(2)} for m in re.finditer(r'(?:^|\n)([^\n]+) \((https?://[^\n]+)\)\n',s)]
for q in extra:logs.append({'queries':q,'candidate_results':additional_candidates,'note':'Candidate URLs transcribed from actual web search responses; raw responses not persisted for these follow-up calls. Results listed jointly, not assigned individually to component queries.'})
e=json.loads((B/'working/drainage_evidence.json').read_text())
decisions=[dict(id=r['id'],title=r['title'],url=r['doi_url'],decision='fulltext assessed for preliminary thematic module' if r['fulltext_status']=='retrieved' else 'awaiting fulltext retrieval; excluded from fulltext count') for r in e['records']]
decisions.extend([
 dict(id='adeogun2015',title='Coupled 1D-2D hydrodynamic inundation model for sewer overflow: Influence of modeling parameters',url='https://doi.org/10.1016/j.wsj.2015.12.001',decision='full HTML retrieved on Springer after Taylor Francis HTTP403; not fully appraised before user steering to plan-first; retained for subsequent screening'),
 dict(id='rtc2024',title='Real-time Regulation of Detention Ponds via Feedback',url='https://par.nsf.gov/servlets/purl/10538689',decision='NSF full PDF retrieved after delay; not fully appraised before user steering to plan-first; retained for subsequent screening'),
 dict(id='oh2023',title='Model predictive control of stormwater basins coupled with real-time data assimilation enhances flood and pollution control under uncertainty',url='https://doi.org/10.1016/j.watres.2023.119825',decision='publisher HTTP403; preprint host DNS failure; abstract only; not counted as fulltext'),
 dict(id='zhou2024',title='Integrating Model Predictive Control With Stormwater System Design: A Cost-Effective Method of Urban Flood Risk Mitigation During Heavy Rainfall',url='https://doi.org/10.1029/2023WR036495',decision='publisher HTTP403 locally; search extract only, not counted as fulltext')])
out=dict(date='2026-11-19',status='preliminary searches stopped after parent conveyed plan-first scope; not exhaustive',search_batches=logs,retrieval_decisions=decisions,note='Search results include reviews/news/nonprimary records preserved in raw results; these are discovery material, not automatically eligible studies. Publisher CDN PDF URLs follow known publisher asset convention and were verified as PDF files. Exact download attempts are recorded in sources/drainage/fetch_status.json and fetch_pdf_status.json.')
p.write_text(json.dumps(out,ensure_ascii=False,indent=2))
print('Logged',sum(len(x['queries']) for x in logs),'actual query strings and',len(decisions),'retrieval decisions')
