from pathlib import Path
import json,hashlib
b=Path('/Users/mac/Desktop/FYP/FloodOpt/literature_review/working'); data=json.loads((b/'hydraulics_screening_input.json').read_text())
seek={1,4,5,10,13,20,21,22,25,26,27,28,29,30,32,36,37,38,41,42,44,46,51,55,58}
context={7:'Dataset for the associated subgrid article; retain as reproducibility context, not independent research report.',34:'Abstract explicitly describes a decade-long review/research note; context and citation discovery, not an independent primary experiment.',45:'Dataset/software companion storm-surge record; associated primary report OA0036 is separately sought.',57:'Software and reproduction scripts; accompanying manuscript should be linked if identified, not counted as independent primary report.'}
rows=[]
for r in data:
 n=int(r['record_id'][2:]);t=r['title'];a=r.get('abstract') or ''; typ=r['type']
 if n in seek:
  decision='seek_fulltext';reason='Directly addresses surface hydraulic approximation, discretization, stability, flood propagation or surface–sewer coupling; eligible or potentially eligible primary report.'
  if not a:reason+=' Abstract unavailable; eligibility remains provisional pending full text.'
  if n in {13,30}:reason='Potentially substantive hydraulic mathematics/numerical chapter; inspect whether original research or contextual synthesis before final eligibility.'
  if n==29:reason='Relevant friction/stability study. Japanese abstract despite English metadata; inspect actual report language rather than excluding on metadata conflict alone.'
 elif n in context:decision='exclude';reason=context[n]
 elif n==31:decision='exclude';reason='Italian-language report per metadata and title; protocol includes English full reports only.'
 elif n==52:decision='exclude';reason='One-way phosphorus advection/transport coupling in Tonle Sap; title provides no flood propagation, hydraulic efficiency or drainage optimization research contribution, abstract unavailable.'
 else:
  decision='exclude';reason='Off-topic sense of local/inertial: '+t[:180]+'. No surface flood hydraulic, drainage or flood-optimization contribution identifiable.'
 rows.append(dict(record_id=r['record_id'],decision=decision,reason=reason,basis='title_and_abstract' if a else 'title_metadata_no_abstract',title=t,doi=r.get('doi'),date='2026-11-19',context_only=n in context,abstract_available=bool(a),screening_note='Single AI-assisted screening process; title-conclusive off-topic triage is rule-assisted.'))
(b/'hydraulics_screening_decisions.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
from collections import Counter
print(len(rows),Counter(r['decision'] for r in rows))
