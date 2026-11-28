import json,pathlib
p=pathlib.Path('working');rows=json.loads((p/'differentiable_screening_input.json').read_text())
seek={203,210,212,216,220,227,234,237,239,245,247,254,267,286,287,288,289,290,291,292,293,296,300,301,302,303,304,305,308,312,313,314,315,317,319,320,321,322,323,324,325}
geology={205,218,222,225,226,259,260,273,276,277,279,282}
ecology={211,223,224,229,230,232,240,242,243,246,249,253,255,256,258,261,266,270,272,278,280}
acoustic={295,298,299,307,310,311,316}
math={294,306,309,318,326}
abstracts={209,214,257,269,284,297}
exclude_reasons={201:'Flood protection policy/legitimacy; no computational hydraulic propagation or gradient-sensitive design identified by title.',202:'Qualitative riverbed-maintenance/flood-protection strategy; abstract does not report a computational hydraulic study.',204:'Paleoflood intensity reconstruction; no computational hydraulic design/derivative method.',207:'SAR segmentation/image classification; differentiation concerns statistical image inference, not hydraulic flooding gradients.',208:'Random-forest/multicriteria flood-risk and land-use susceptibility assessment; no surface-flow solver or hydraulic design optimization.',212:'',231:'Supplementary material; not independent primary research report.',233:'Susceptibility mapping without hydraulic propagation or flood/drainage optimization.',238:'Spatial risk assessment using multisource data, no hydraulic method identified.',248:'Statistical flood-frequency mixture model, no hydraulic propagation/design.',251:'Dataset for generic hybrid hydrological prediction; not independent full research report.',252:'Passenger evacuation-time prediction; no hydraulic propagation or drainage optimization.',265:'Result artifact for lumped Xin’anjiang prediction study, not independent primary report.',268:'Code artifact for generic lumped Xin’anjiang prediction; not full research report.',274:'Code artifact for cross-basin hydrological prediction, not independent research report.',281:'Portuguese social/environmental-racism exposure study, also outside hydraulic methods scope.',283:'Corrupted metadata for generic drought/agriculture text, no hydraulic modelling study identifiable.',285:'Nuclear/passive thermal-hydraulic safety system; unrelated hydraulic meaning.'}
out=[]
for r in rows:
 n=int(r['record_id'][2:]);d='seek_fulltext' if n in seek else 'exclude'
 if d=='seek_fulltext':
  if n in {203,212,227,237,267}: reason='Potentially relevant computational flood hydraulics/uncertainty study; retain for full-text eligibility, including potential handoff to hydraulics domain.'
  elif n in {216,234,254,296,302,317,319}:reason='Uncertain from title/available abstract whether physical hydraulic modelling meets scope; retain conservatively for full-text scope/type confirmation.'
  elif n==245:reason='Differentiable channel routing explicitly compared with Muskingum routing; retain to assess hydraulic relevance rather than exclude as generic lumped runoff.'
  else:reason='Direct shallow-water hydraulic adjoint/AD, gradient calibration/control, or numerical derivative/solver method potentially relevant to RQ1/RQ2.'
 elif n in geology:reason='Geology/petrology/paleontology/flood-sediment study; no relevant computational hydraulic method.'
 elif n in ecology:reason='Ecology, genetics, vegetation, crop response or soil ecology; no flood hydraulic propagation/design method.'
 elif n in acoustic:reason='Underwater acoustics/tomography/geoacoustic inversion; shallow-water acoustic environment is not shallow-water hydraulic flow.'
 elif n in math:reason='Self-adjointness/Lie symmetries of generalized wave PDE; no computational surface-flood hydraulic solver, gradient validation, or design application.'
 elif n in abstracts:reason='Conference abstract only; protocol requires full research report, not abstract/slides.'
 else:reason=exclude_reasons.get(n,'Social vulnerability, governance, spatial risk/resilience differentiation or historical/statistical flood characterization; no computational hydraulic propagation or gradient-sensitive flood/drainage optimization identified.')
 out.append(dict(record_id=r['record_id'],title=r['title'],decision=d,reason=reason,basis='title and supplied OpenAlex abstract' if r.get('abstract') else 'title and supplied OpenAlex metadata; abstract unavailable',reviewer='Single AI-assisted domain screening process',screened_date='2026-11-19',provisional_fulltext_eligibility=d=='seek_fulltext'))
(p/'differentiable_screening_decisions.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
print('Screened',len(out),'seek',sum(x['decision']=='seek_fulltext' for x in out),'exclude',sum(x['decision']=='exclude' for x in out))
print('\n'.join(x['record_id']+' '+x['title'] for x in out if x['decision']=='seek_fulltext'))
