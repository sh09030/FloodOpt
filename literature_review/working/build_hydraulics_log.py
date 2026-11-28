from pathlib import Path
import json
W=Path('/Users/mac/Desktop/FYP/FloodOpt/literature_review/working')
date='2026-11-19'; rows=[]
results={
'bates':[('A simple raster-based model for flood inundation simulation','https://www.sciencedirect.com/science/article/pii/S002216940000278X'),('Journal of Hydrology 236 (2000) 54–77 — primary article PDF','https://www.catalytics.asia/wp-content/themes/catalytics/flood/Bates%20and%20De%20Roo%202000%20lisfloodI.pdf')],
'neal':[('How much physical complexity is needed to model flood inundation?','https://eprints.whiterose.ac.uk/id/eprint/79279/1/Neal_revised.pdf')],
'hunter':[('An adaptive time step solution for raster-based storage cell modelling of floodplain inundation','https://www.sciencedirect.com/science/article/pii/S0309170805000850'),('An adaptive time step solution — author-hosted primary article copy indexed by search','https://www.academia.edu/4765213/An_adaptive_time_step_solution_for_raster_based_storage_cell_modelling_of_floodplain_inundation')],
'coulthard':[('Integrating the LISFLOOD-FP 2D hydrodynamic model with the CAESAR model: implications for modelling landscape evolution','https://hull-repository.worktribe.com/output/368990')],
'shaw':[('LISFLOOD-FP 8.0: the new discontinuous Galerkin shallow-water solver for multi-core CPUs and GPUs','https://gmd.copernicus.org/articles/14/3577/2021/gmd-14-3577-2021.pdf')],
'horritt02':[('Evaluation of 1D and 2D numerical models for predicting river flood inundation','https://www.sciencedirect.com/science/article/pii/S002216940200121X'),('Evaluation of 1D and 2D numerical models — primary article PDF','https://repository.geologyscience.ru/bitstreams/19fc9c9d-b194-454a-adb3-85c1c188a690/download')],
'parallel':[('Parallelisation of storage cell flood models using OpenMP','https://www.sciencedirect.com/science/article/abs/pii/S1364815208002363')],
'horritt01':[('Predicting floodplain inundation: raster-based modelling versus the finite-element approach','https://onlinelibrary.wiley.com/doi/10.1002/hyp.188'),('Predicting floodplain inundation — primary article PDF','https://catalytics.asia/wp-content/themes/catalytics/flood/Horritt%20and%20Bates%202001.pdf')]
}
queries=[
('Bates de Roo 2000 simple raster based model flood inundation simulation pdf','bates'),
('Hunter 2005 adaptive time step solution raster based storage cell modelling pdf','hunter'),
('Neal 2012 evaluating complexity flood inundation models pdf','neal'),
('Coulthard 2013 integrating LISFLOOD FP CAESAR hydraulic model pdf','coulthard'),
('"LISFLOOD-FP 8.0" model pdf Shaw 2021','shaw'),
('"An adaptive time step solution" Hunter 2005 pdf','hunter'),
('"Integrating the LISFLOOD" Coulthard pdf 2013','coulthard'),
('Hunter Horritt Bates Wilson Werner 2005 adaptive time step pdf bristol','hunter'),
('Neal Fewtrell Trigg 2009 Parallelisation storage cell flood models OpenMP pdf','parallel'),
('Horritt Bates 2002 Evaluation 1-D 2-D numerical models predicting river flood inundation pdf','horritt02'),
('"Hunter" "2005.03.007" pdf','hunter'),
('"Integrating" "Coulthard" "esp.3478" pdf fulltext','coulthard'),
('"An adaptive time step solution" filetype:pdf','hunter'),
('"An adaptive time step solution for raster-based" pdf Hunter','hunter'),
('"Integrating the LISFLOOD-FP" "pdf" Coulthard -site:researchgate.net -site:sciencedirect.com','coulthard'),
('"Hunter" "adaptive time" "catalytics"','hunter'),
('"Predicting floodplain inundation" "825" "doi"','horritt01')]
for q,k in queries:
 rows.append(dict(date=date,engine='web.run search_query',query=q,relevant_results=[dict(title=t,url=u) for t,u in results[k]],note='Relevant returned/located candidate links recorded; this is not the complete search-engine result list. Multi-query batches return combined results, so attribution within a batch is approximate. The shortened DOI query returned many unrelated papers and was not used as substantive evidence.' if '2005.03.007' in q else 'Relevant candidate results from batch; duplicate hits deduplicated here.'))
retrieval=[]
for k,file in [('bates','BatesDeRoo2000.pdf'),('neal','Neal2012.pdf'),('shaw','Shaw2021.pdf'),('horritt02','HorrittBates2002.pdf'),('horritt01','HorrittBates2001.pdf')]:
 url=next(u for t,u in results[k] if ('pdf' in u.lower() or '/download' in u))
 retrieval.append(dict(date=date,url=url,title=results[k][0][0],status='Downloaded PDF; extracted text preserved with PDF page markers',local_path=str(W.parent/'sources'/file),decision='Included primary full-text evidence'))
retrieval += [dict(date=date,url='https://hull-repository.worktribe.com/output/368990',title=results['coulthard'][0][0],status='urllib download403; web.open403; indexed repository metadata/abstract available',decision='Context only, not full-text evidence'),dict(date=date,url=results['hunter'][1][1],title=results['hunter'][0][0],status='urllib download403; search-indexed primary article extracts available',decision='Method context only, no complete full-text appraisal'),dict(date=date,url='https://www.researchgate.net/profile/Jorge-Ramirez-3/publication/259537863_Integrating_the_LISFLOOD-FP_2D_hydrodynamic_model_with_the_CAESAR_model_implications_for_modelling_landscape_evolution/links/5a932ca60f7e9ba4296f4bc1/Integrating-the-LISFLOOD-FP-2D-hydrodynamic-model-with-the-CAESAR-model-implications-for-modelling-landscape-evolution.pdf',title=results['coulthard'][0][0],status='urllib download403',decision='Unavailable'),dict(date=date,url=results['parallel'][0][1],title=results['parallel'][0][0],status='Publisher abstract and repository metadata located; no complete PDF retrieval attempted after sufficient primary full texts obtained',decision='Candidate not included in substantive synthesis; timing claims from other publications not treated as direct reading')]
(W/'hydraulics_search_log.json').write_text(json.dumps(dict(search_date=date,search_type='Targeted foundation/reference chasing and accessibility search; not exhaustive',queries=rows,retrievals=retrieval,local_reference_reading=['Bates2010 supplied PDF/text','de Almeida2012 supplied PDF/text','de Almeida2013 supplied PDF/text'],screening_summary=dict(full_text_primary_included=8,additional_full_texts_retrieved=5,access_limited_context=2,other_candidate_not_appraised=1),provenance_note='URLs and outcomes recorded from actual calls. Queries are exact. Relevant result titles/URLs are a compact reconstruction, not a saved complete ranked export.'),indent=2))
print('queries',len(rows),'retrieval records',len(retrieval))
