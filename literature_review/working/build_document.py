from pathlib import Path
import json,re,shutil,textwrap
from PIL import Image
from docx import Document
from docx.shared import Inches,Pt,RGBColor,Mm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
P=Path(__file__).resolve().parents[1];W=P/'working';O=P/'output';F=W/'figures';F.mkdir(exist_ok=True)
core=json.loads((W/'normalized_core.json').read_text());stats=json.loads((O/'selection_counts.json').read_text())
D=Document(); sec=D.sections[0];sec.page_height=Mm(297);sec.page_width=Mm(210);sec.top_margin=Mm(21);sec.bottom_margin=Mm(20);sec.left_margin=Mm(23);sec.right_margin=Mm(22)
styles=D.styles
for name in ['Normal','Body Text','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption']:
 styles[name].font.color.rgb=RGBColor(0,0,0)
styles['Normal'].font.name='Times New Roman';styles['Normal'].font.size=Pt(11);styles['Normal'].paragraph_format.line_spacing=1.12;styles['Normal'].paragraph_format.space_after=Pt(6)
for n,size in [('Title',25),('Subtitle',13),('Heading 1',16),('Heading 2',13),('Heading 3',11.5)]:
 styles[n].font.name='Arial';styles[n].font.size=Pt(size);styles[n].font.color.rgb=RGBColor(0,0,0)
 styles[n].paragraph_format.space_before=Pt(14);styles[n].paragraph_format.space_after=Pt(7);styles[n].paragraph_format.keep_with_next=True
styles['Caption'].font.name='Arial';styles['Caption'].font.size=Pt(9);styles['Caption'].font.italic=False
D.core_properties.title='FloodOpt Literature Review';D.core_properties.subject='Hydraulics differentiable simulation and drainage optimization';D.core_properties.author='FloodOpt project';D.core_properties.keywords='FloodOpt PRISMA local inertial drainage differentiable hydraulics'
# Page fields
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
r=footer.add_run('FloodOpt literature review  |  ');r.font.size=Pt(8)
fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');footer._p.append(fld)

def inline(p,s):
 s=s.replace('`','')
 s=re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)',r'\1',s)
 # Human readable DOI hyperlinks and restrained bold.
 pat=r'(\[[^\]]+\]\(https?://.*?\)(?=[,.;\s]|$)|\*\*[^*]+\*\*)'
 for chunk in re.split(pat,s):
  if not chunk:continue
  m=re.fullmatch(r'\[([^\]]+)\]\((https?://.*)\)',chunk)
  if m:
   h=OxmlElement('w:hyperlink');rid=p.part.relate_to(m.group(2),'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True);h.set(qn('r:id'),rid)
   run=OxmlElement('w:r');props=OxmlElement('w:rPr');color=OxmlElement('w:color');color.set(qn('w:val'),'000000');props.append(color);run.append(props);t=OxmlElement('w:t');t.text=m.group(1);run.append(t);h.append(run);p._p.append(h)
  else:
   rr=p.add_run(chunk[2:-2] if chunk.startswith('**') else chunk);rr.bold=chunk.startswith('**')
def para(s,style=None):
 p=D.add_paragraph(style=style);inline(p,s);return p

def md(text,base=1):
 blocks=re.split(r'\n\s*\n',text.strip())
 for b in blocks:
  b=b.strip()
  if not b:continue
  if b.startswith('#'):
   lines=b.splitlines()
   for line in lines:
    m=re.match(r'^(#+)\s+(.+)',line)
    if m:D.add_heading(m.group(2),min(3,base+len(m.group(1))-1))
    else:para(line)
  elif b.startswith('[EQUATION '):
   key=re.search(r'\[EQUATION (\w+)\]',b).group(1);p=D.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run().add_picture(str(F/(key+'.png')),width=Inches(min(6.05,Image.open(F/(key+'.png')).width/230)));p.paragraph_format.keep_with_next=True
  else:para(re.sub(r'\n',' ',b))
def table(headers,rows,widths=None):
 t=D.add_table(rows=1,cols=len(headers));t.style='Table Grid';t.autofit=False
 for c,s in zip(t.rows[0].cells,headers):c.text=s
 hdr=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(hdr)
 for vals in rows:
  row=t.add_row()
  for c,s in zip(row.cells,vals):c.text=str(s)
 for row in t.rows:
  trpr=row._tr.get_or_add_trPr();el=OxmlElement('w:cantSplit');trpr.append(el)
  for j,c in enumerate(row.cells):
   if widths:c.width=Inches(widths[j])
   for p in c.paragraphs:
    p.paragraph_format.space_after=Pt(4);p.paragraph_format.space_before=Pt(4)
    for r in p.runs:r.font.name='Arial';r.font.size=Pt(9)
 for c in t.rows[0].cells:
  for p in c.paragraphs:
   for r in p.runs:r.bold=True
 return t

D.add_heading('FloodOpt Literature Review',0)
para('Hydraulics Differentiable Simulation and Drainage Optimization','Subtitle')
para('PRISMA informed evidence synthesis and systematic search audit','Subtitle')
para('19 November 2026')
para('Prepared for the FloodOpt final year project')
para('This review explains the numerical foundations, differentiation methods and drainage decisions that shape FloodOpt, assesses their evidence, and proposes a verification-led research programme.')
para('**Coverage and status** 43 full texts received targeted critical assessment. The indexed search returned 883 appearances and 850 unique records. Wider full-text assessment remains open; the selection audit and registers preserve that work explicitly. This version must not be described as a completed exhaustive systematic review.')
para('**Principal implication** FloodOpt’s contribution needs to be established through its constrained design formulation, gradient checks and independent hydraulic evaluation. Existing research already supplies local-inertial solvers, hydraulic adjoints, differentiable inlet abstractions and drainage optimization.')
para('Original papers and hydraulic code were preserved. This report does not present new hydraulic simulation results or independently reproduced literature experiments.')
D.add_page_break()
D.add_heading('Reading guide',1)
for s in ['Purpose and principal findings','Review status and methods','Hydraulic foundations and computational tradeoffs','GPU computing and performance comparisons','Differentiable hydraulic models and gradients','Drainage intervention design and control','Mathematical connections for FloodOpt','Evidence across the modelling chain','Research position and recommended experiments','Limitations and completion requirements','Selection audit and reporting crosswalk','Study evidence cards and references']:para(s,'List Bullet')
para('Read the principal findings and research position for project planning. Use the mathematical section for units, fluxes, CFL, saturation and objective interpretation. Study cards provide claim locators. CSV/JSON appendices preserve individual selection decisions and unresolved reports.')
parent=(W/'parent_synthesis.md').read_text()
# Split parent at H2s; insert specialist chapters after methods.
parts=re.split(r'(?m)^## ',parent)[1:]
for ix,part in enumerate(parts):
 if part.startswith('Research position and recommended FloodOpt experiments'):
  D.add_heading('Closest capabilities and the FloodOpt research position',1)
  table(['Study','Model or derivative','Design or drainage evidence','Qualification'],[
  ['Bates2010 and de Almeida2012/2013','Local-inertial hydraulic schemes; stability and applicability analysis','Hydraulic foundation for repeated flood simulations','Numerical robustness does not restore omitted advection.'],
  ['GuoLeitao2025','Differentiable learned surrogate of flood response','Terrain/building raster design; simulator reevaluation','Drainage construction excluded; surrogate distribution shift matters.'],
  ['Li2026Inunda','PyTorch local-inertial model; truncated reverse pass','Differentiable inlet-capacity abstraction; external SWMM exchange','SWMM exchange detached; complete-event derivatives not established by forward scores.'],
  ['Liu2026Hydrograd','Full-SWE steady and unsteady derivative methods','Calibration and closure-learning evidence','Preprint; branch-dependent gradient discrepancies and wetting failures disclosed.'],
  ['Xu2026 DiffSWE2d','PyTorch full SWE with active-branch derivatives','Waveform inversion and forward experiments','Preprint; detached CFL and regularization qualify gradient.'],
  ['Martinez2021','SWMM/Surf-2D simulation and evolutionary search','Green-grey infrastructure design and hydraulic assessment','Sequential selection and limited storm example.'],
  ['Zhang2026','Differentiable neural internal models','Drainage MPC precedent','Abstract/metadata only here; quantitative comparison awaits full text.'],
  ['Proposed FloodOpt study','Verified local-inertial solver with audited design sensitivities','Constrained inlet-capacity allocation and independent evaluation','A research proposal requiring experiments; no advance novelty certificate.']],[1.2,1.6,1.65,1.6])
  para('Table Interpretations apply to the inspected version and evidence. A feature unreported in that material is not proved absent from all software versions.','Caption')
 md('## '+part,base=0)
 if part.startswith('Review questions and methods'):
  # Table of actual indexed searches
  logs=json.loads((P/'searches/search_log.json').read_text());D.add_heading('Indexed search yields',2)
  table(['Search','Exact title query','Retrieved'],[[x['id'],x['terms'],x['retrieved']] for x in logs],[.6,4.65,.8])
  for g,title in [('hydraulics','Hydraulic foundations and numerical verification'),('gpu','GPU computing and fair performance comparisons'),('differentiable','Differentiable hydraulics and gradient evidence'),('drainage','Drainage intervention design and control')]:
   D.add_heading(title,1)
   text=(W/(g+'_synthesis.md')).read_text()
   text=re.sub(r'^# .*?\n','',text,count=1)
   # Remove preliminary framing paragraphs without changing technical qualifications.
   paras=text.strip().split('\n\n')
   if g in ['hydraulics','differentiable','drainage']:paras=paras[1:]
   text='\n\n'.join(paras)
   text=re.sub(r'A strong subsequent whole-project review should.*?For now, the defensible conclusion is precise:', 'Across this evidence, the defensible conclusion is:',text,flags=re.S)
   text=text.replace('in this preliminary literature investigation','in this literature review')
   md(text,base=1)
# Selection audit, counts and methodology crosswalk
D.add_page_break();D.add_heading('Selection audit and reporting crosswalk',1)
para('Counts describe this saved review state. Open retrieval and appraisal states are visible. Assessed reports from supplementary identification enter the technical synthesis; they do not close the wider indexed selection process.')
p=D.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run().add_picture(str(F/'selection_audit.png'),width=Inches(5.65))
para('Figure 1 Selection and assessment audit as of 19 November 2026. Every indexed state reconciles to the saved register.','Caption')
D.add_heading('Engineering appraisal framework',2)
table(['Domain','Questions asked','Interpretation'],[
['Physical accounting','Are states, fluxes, geometry, boundaries and sources explicit? Are corrections tracked?','Conservative internal transfer does not certify external budgets or physical accuracy.'],
['Numerical evidence','Are equilibrium, positivity, wet/dry behaviour, grid/time sensitivity and challenging regimes tested?','Tests establish behaviour only for the tested cases and references.'],
['Predictive validation','Are observations independent of calibration and reference generation?','Synthetic truth, model intercomparison and observations have different evidential roles.'],
['Derivative evidence','What is differentiated? Are finite differences/Taylor checks reported?','Detachments, limiters, smoothing and truncation qualify the gradient.'],
['Design evidence','Are objectives, constraints, baselines, cost and held-out evaluation explicit?','Lower training/design loss alone does not establish buildable or robust benefit.'],
['Reproducibility','Are versions, inputs, code, hardware, precision and all run settings available?','A code link alone may leave key performance or validation results unreproducible.']],[1.1,2.55,2.4])
D.add_heading('PRISMA and PRISMA S reporting crosswalk',2)
table(['Reporting element','Location or artifact','Status'],[
['Questions and eligibility','Review questions and methods; PROTOCOL.md','Documented; protocol unregistered'],
['Information sources and search','Methods; searches/search_log.json and raw pages','Actual sources disclosed; licensed databases unsearched'],
['Selection and deduplication','screening_register.csv and supplementary_register.csv','Indexed screen complete; fulltext assessment open'],
['Retrieval and exclusions','Domain retrieval logs; assessment_backlog.csv','Bounded attempts; damaged/identity cases distinguished'],
['Data collection and appraisal','evidence_matrix.csv/json; study cards','43 targeted fulltext assessments; broader queue incomplete'],
['Synthesis methods','Methods and thematic chapters','Narrative; no incompatible outcome pooling'],
['Selection results and flow','Figure1; selection_counts.json','Reconciled partial audit, not closed inclusion flow'],
['Bias and certainty','Appraisal, thematic critique and limitations','Qualitative engineering judgements; no validated composite score'],
['Registration and amendments','PROTOCOL.md; request logs and implementation plan','Not registered; pagination fallback retained'],
['Availability','Local artifact folder and attached registers','Source access/redistribution terms still apply']],[1.5,3,1.55])
para('Method references: PRISMA2020 statement, https://doi.org/10.1136/bmj.n71; PRISMA-S, https://doi.org/10.1186/s13643-020-01542-z. Reporting frameworks do not imply independent human duplicate screening or full completion of the open selection states.')
D.add_page_break();D.add_heading('Study evidence cards',1)
para('The following cards identify the assessed source and the principal limitations used in this synthesis. Full structured extraction is retained in evidence_matrix.json/csv. These are qualitative appraisals; absence of a reported check in inspected material is not proof that an implementation lacks that property.')
for r in core:
 if not r['read']:continue
 D.add_heading(r['id']+' '+str(r['year']),2)
 para(r['title'])
 findings=r.get('findings',''); findings=' '.join(findings) if isinstance(findings,list) else findings
 limitations=r.get('limitations','');limitations=' '.join(limitations) if isinstance(limitations,list) else limitations
 loc='; '.join(r.get('exact_locators') or r.get('evidence_locators') or [])
 para('**Evidence** '+findings)
 para('**Limits** '+limitations)
 para('**Locator** '+loc)
 if r.get('publication_status'):para('**Version or publication status** '+r['publication_status'])
D.add_heading('Access limited references and unresolved close comparators',1)
for r in core:
 if r['read']:continue
 para('**'+r['id']+'** '+r['title']+'. '+('https://doi.org/'+r['doi'] if r['doi'] else r.get('url','')))
 para('Status: '+str(r.get('reading_status') or r.get('read_status') or r.get('full_read_status') or r.get('fulltext_status') or 'not fully assessed')+'. Detailed quantitative claims are not treated as verified fulltext evidence.')
D.add_page_break();D.add_heading('References',1)
for r in core:
 authors=', '.join(r.get('authors',[]));doi=r['doi'];url='https://doi.org/'+doi if doi else r.get('url','')
 para('['+r['id']+'] '+authors+' ('+str(r['year'])+'). '+r['title']+'. '+url)
D.add_heading('Companion files',1)
for s in ['screening_register.csv records every unique indexed screen and its provenance.','supplementary_register.csv links additional reports identified outside indexed searches.','assessment_backlog.csv preserves all unresolved indexed retrieval and appraisal states.','evidence_matrix.csv and evidence_matrix.json hold structured assessments and claim locators.','references.bib provides verified source identifiers, with publication/version qualifications retained in the report.','selection_counts.json stores the measured selection audit.','PROTOCOL.md, working scripts, raw searches and domain logs retain the research trail.']:para(s,'List Bullet')
for element in list(D.styles.element.iter(qn('w:pBdr'))):
 element.getparent().remove(element)
for element in list(D.element.iter(qn('w:pBdr'))):
 element.getparent().remove(element)
D.save(O/'FloodOpt_Literature_Review.docx')
print('saved',len(D.paragraphs),'paragraphs',len(D.tables),'tables',len(core),'references')
