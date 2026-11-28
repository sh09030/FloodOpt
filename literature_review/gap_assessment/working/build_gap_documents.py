from pathlib import Path
import json, csv, hashlib
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'; OUT.mkdir(exist_ok=True)
BASE=ROOT.parent
rows=[]
def study(id,name,doi,status,established,unresolved,locator,source):
 rows.append(dict(id=id,study=name,doi=doi,assessment=status,established=established,
                  relevance_and_boundary=unresolved,locator=locator,source=source))

study('R1','Guo and Leitao 2025','10.2166/bgs.2025.042','Targeted full text',
 'Surrogate gradients optimize terrain and building configurations; altered designs are evaluated in CADDIES.',
 'Drainage network construction is outside the design scope; drainage placement is future work. No directional gradient check was identified in the inspected main text.',
 'Sections 2.1–2.3, pp.126–127; 3.4, p.129; 5–6, pp.131–136.',
 'sources/Guo-Leitao-2025-highlighted-drainage-future-work.txt')
study('R2','Li 2026 Inunda','10.48550/arXiv.2607.09614','Targeted full text',
 'Differentiable local-inertial surface solver; rate- and water-limited inlet sink. Describes truncated backpropagation and checkpointing.',
 'Already establishes the inlet abstraction. The inspected manuscript does not demonstrate the proposed budgeted inlet allocation experiment. External SWMM exchanges are detached.',
 'Sections 2.4–2.5, PDF pp.4–5; supplied manuscript headed 13 July 2026, stamped arXiv v1 10 July.',
 'sources/Inuanda_2026_annotated.txt')
study('R3','Monnier et al 2016','10.1016/j.advwatres.2016.07.005','Targeted full text newly closed',
 'Wet–dry finite-volume hydraulics, adjoint sensitivities and inverse estimation. Explicit directional finite-difference gradient validation procedure.',
 'Refutes a broad claim that hydraulic gradient verification is absent. Experiments infer roughness and inflow rather than allocate inlet capacity under a design budget.',
 'HAL hal-01344008v2, 2019 deposit of 2016 study; Section 4.4 and Table 1, PDF pp.26–29; Appendix B, pp.33–35.',
 'sources/Monnier2016_verified.txt')
study('R4','Liu 2026 Hydrograd','10.48550/arXiv.2611.11540','Targeted full text',
 'Steady and unsteady differentiable SWE methods; finite-difference checks distinguish smooth and wetting behaviour.',
 'Table 1 reports derivative discrepancies up to 0.11 in wetting cases. This motivates testing decision consequences; it does not establish that every AD gradient is wrong.',
 'Sections 2.3–2.6; 4.5–4.6, Table 1, PDF p.22; 5.3, p.25. Preprint v1.',
 'sources/Hydrograd2026.txt')
study('R5','Cardoso Bihlo and Bihlo 2026 Aegir','10.48550/arXiv.2604.07129','Targeted full text newly closed',
 'Differentiable coastal hydrodynamics demonstrates breakwater placement and topology design with a material-volume penalty.',
 'Refutes generic novelty of gradient-based flood protection design with a budget. Coastal barriers differ from water-limited drainage sinks; penalty formulation is not a proof of hard feasibility.',
 'Sections 3.3, PDF pp.5–6; 4.2.1–4.2.2, pp.11–12; Appendix A.2, pp.21–22. Preprint v1.',
 'sources/Aegir2026_verified.txt')
study('R6','Xu 2026 DiffSWE2d','10.48550/arXiv.2609.11426','Targeted full text',
 'PyTorch finite-volume SWE and boundary inversion; a withheld gauge evaluates the inferred tsunami forcing.',
 'Hydraulic inversion already exists in PyTorch. CFL time selection is detached; no inlet-capacity allocation study was identified in the inspected sections.',
 'Sections 2.2–2.5, PDF pp.2–4; Section 4, pp.6–9; Section 5, pp.9–10. Preprint v1.',
 'sources/DiffSWE2026.txt')
study('R7','Pujol et al 2022','10.5194/gmd-15-6085-2022','Targeted full text',
 'Conservative multidimensional hydrological–hydraulic coupling with algorithmically differentiated variational assimilation.',
 'Good stage fits can coexist with poorly recovered upstream hydrographs. A low loss alone does not identify a unique physical parameter field.',
 'Sections 2.2–2.4, pp.6089–6093; 3.3.2, pp.6103–6105; Appendix A, pp.6107–6109.',
 'sources/Pujol2022.txt')
study('R8','Martinez et al 2021','10.3390/hydrology8030110','Targeted full text',
 'SWMM/NSGA-II green infrastructure allocation and combined green–grey hydraulic assessment; limits infiltration by available water.',
 'Design optimization and water-availability clipping are established. Some storage becomes unused after combined assessment, showing why final hydraulic evaluation matters.',
 'Section 3.1, PDF pp.4–5; Section 3.3, Eq.13, p.7; Sections 5–6, pp.13–14.',
 'sources/drainage/martinez2021.txt')
study('R9','Zhang et al 2026','10.1016/j.watres.2025.125188','Partial article and repository',
 'Publisher abstract/conclusion describe neural surrogate gradients for drainage MPC with L-BFGS-B. Retrieved code supplies TensorFlow objective gradients to SciPy.',
 'Operational controls differ from permanent capacity allocation. Full article and supplement are unresolved, so detailed gradient testing, timing fairness and validation coverage remain unknown.',
 'Publisher abstract/conclusions; GNN-UDS surrogate/mpc.py, lines 589–597 and 700–709, retrieved 19 Nov 2026.',
 'gap_assessment/sources/zhang_mpc_code.py')
study('R10','Pujol et al 2024','10.1016/j.jhydrol.2024.131885','Abstract only access limited',
 'Institutional abstract reports differentiable urban SWE inference of friction and inflow using gauges and high-water marks.',
 'This is a close urban hydraulic comparator. The available abstract cannot establish the presence or absence of detailed gradient checks or design experiments.',
 'IRD Horizon fdi:010091323, abstract; HAL hal-04643149v1 returned an access challenge.',
 'https://www.documentation.ird.fr/hor/fdi:010091323')
study('R11','Pujol Chen and Garambois 2025','10.1016/j.advwatres.2025.104978','Publisher preview only',
 'Publisher preview describes rainfall/infiltration SWE source terms and gradient-based inference of distributed infiltration parameters.',
 'Source-term gradients and identifiability are directly relevant. Full methods, derivative checks and any optimization overlap remain unresolved.',
 'Publisher overview of Sections 2–3 and conclusion; HAL hal-05228260 identified, full text not assessed.',
 'https://www.sciencedirect.com/science/article/pii/S0309170825000922')
study('R12','Souhar and Faure 2011','10.1002/fld.2263','Abstract only access limited',
 'Abstract describes automatic differentiation for local hydraulic sensitivity and comparison against forward divided differences.',
 'Older hydraulic differentiation precedent. The available 2007 two-dimensional paper has a different DOI and is not a substitute for this 2011 article.',
 'Publisher abstract; full text of the exact 2011 article remains unresolved.',
 'https://doi.org/10.1002/fld.2263')

(OUT/'closest_work_matrix.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
with (OUT/'closest_work_matrix.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def base(title,short=False):
 d=Document();s=d.sections[0];s.page_width=Inches(8.5);s.page_height=Inches(11)
 s.top_margin=Inches(.62 if short else .72);s.bottom_margin=Inches(.58 if short else .65)
 s.left_margin=s.right_margin=Inches(.72)
 for n in ['Normal','Body Text','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption']:
  st=d.styles[n];st.font.name='Arial';st.font.color.rgb=RGBColor(0,0,0)
 d.styles['Normal'].font.size=Pt(10.2 if short else 10.5)
 d.styles['Normal'].paragraph_format.line_spacing=1.08
 d.styles['Normal'].paragraph_format.space_after=Pt(5 if short else 7)
 for n,z in [('Title',20 if short else 24),('Subtitle',11),('Heading 1',14),('Heading 2',11.5)]:
  d.styles[n].font.size=Pt(z);d.styles[n].paragraph_format.space_before=Pt(10);d.styles[n].paragraph_format.space_after=Pt(5)
 for st in d.styles:
  for el in st.element.xpath('.//w:pBdr'):el.getparent().remove(el)
 d.core_properties.title=title;d.core_properties.author='FloodOpt project'
 p=s.footer.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
 p.add_run('FloodOpt | 19 November 2026 | ').font.size=Pt(8)
 fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');p._p.append(fld)
 d.add_paragraph(title,'Title');return d

def para(d,s,boldlead=None):
 p=d.add_paragraph()
 if boldlead and s.startswith(boldlead):p.add_run(boldlead).bold=True;p.add_run(s[len(boldlead):])
 else:p.add_run(s)
 return p
def head(d,s):d.add_heading(s,1)
def page(d,s):
 p=d.add_heading(s,1);p.paragraph_format.page_break_before=True
def table(d,records):
 t=d.add_table(rows=1,cols=4);t.autofit=False
 widths=[.7,1.27,2.5,2.45]
 for c,s in zip(t.rows[0].cells,['Ref','Evidence level','What is established','Boundary for FloodOpt']):c.text=s
 rep=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(rep)
 for r in records:
  cells=t.add_row().cells
  for c,s in zip(cells,[r['id']+'\n'+r['study'],r['assessment'],r['established'],r['relevance_and_boundary']]):c.text=s
 for i,row in enumerate(t.rows):
  row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
  for j,c in enumerate(row.cells):
   c.width=Inches(widths[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   tc=c._tc.get_or_add_tcPr();b=OxmlElement('w:tcBorders')
   for edge in ['top','left','bottom','right']:
    e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');b.append(e)
   tc.append(b);mar=OxmlElement('w:tcMar')
   for edge in ['top','left','bottom','right']:
    e=OxmlElement('w:'+edge);e.set(qn('w:w'),'75');e.set(qn('w:type'),'dxa');mar.append(e)
   tc.append(mar)
   if i==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EEEEEE');tc.append(sh)
   for p in c.paragraphs:
    p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(2)
    for run in p.runs:run.font.size=Pt(9);run.bold=i==0
 return t
def equation(d,name,caption):
 p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run().add_picture(str(ROOT/'working'/(name+'.png')),width=Inches(5.3))
 para(d,caption)

d=base('FloodOpt closest work and research gap assessment')
para(d,'Source backed comparison and a falsifiable research question | 19 November 2026','Source backed')
head(d,'Decision')
para(d,'The defensible next study is to test whether gradient approximations near wetting, drying and water-limited drainage change feasible drainage-capacity allocations and their independently evaluated flood-reduction performance. This is a candidate evidence gap within the assessed literature, not a proven universal absence or a claim of being first.')
head(d,'What the evidence rules out')
for s in [
 'A differentiable flood solver is not sufficient novelty: Inunda, DiffSWE2d, Hydrograd and earlier adjoint models already provide relevant capabilities [R2–R4, R6–R7].',
 'A differentiable capacity-limited inlet sink is already described by Inunda [R2, Section 2.5]. Water-availability clipping is also established in related surface infiltration modelling [R8, Eq.13].',
 'Gradient-based hydraulic design with resource limits already exists in coastal breakwater experiments [R5, Section 4.2]. Neural gradient-based urban drainage control also exists [R9].',
 'Gradient verification is not an unaddressed idea: Monnier gives an explicit directional test and Hydrograd reports finite-difference comparisons [R3, Appendix B; R4, Table 1].']:
 para(d,s)
head(d,'What this assessment delivers')
para(d,'Twelve comparators are distinguished by evidence level. Eight received targeted inspection of relevant full-text methods, results and limitations; four have partial text, abstracts or code only. The Monnier and Aegir files previously marked unassessed have now been validated as readable PDFs and critically inspected. This closes those two local assessment gaps. It does not close the wider review backlog.')
para(d,'The companion one-page argument provides a supervisor-ready statement. The matrix CSV/JSON preserves claims, source paths and locators. Access attempts and targeted search results are retained separately. Original papers, solver code and the previous review outputs were preserved.')
para(d,'No new hydraulic simulation, derivative test or optimizer experiment was run for this literature assessment. The experiment below is proposed work.')

page(d,'Closest work comparison one')
para(d,'Read the last column as the boundary of evidence inspected here. An unreported experiment is not proof that a method cannot perform it. Source assessments and exact locators follow in the evidence and reference sections.')
table(d,rows[:6])

page(d,'Closest work comparison two')
para(d,'Full text means targeted critical inspection, not independent numerical reproduction. The partial and access-limited records cannot support detailed negative claims.')
table(d,rows[6:])

page(d,'Evidence on drainage and gradient memory')
head(d,'Inunda directly overlaps the proposed inlet model')
para(d,'Section 2.5 describes an inlet sink limited by both its capacity and available ponded water, with a pipe reservoir and optional delayed outfall. The author explicitly identifies inlet capacity as a potential differentiable parameter [R2, PDF p.5]. Consequently, implementing min(capacity, available water per step) cannot establish FloodOpt novelty. The assessed manuscript primarily demonstrates hydraulic applications and parameter calibration; a budgeted permanent inlet allocation study was not identified in the inspected material.')
para(d,'Section 2.4 distinguishes two memory mechanisms. Checkpointing recomputes intermediate states and can preserve the gradient of the chosen discrete trajectory. Truncation carries the numerical state forward but detaches it between chunks, removing sensitivity paths across those boundaries. The forward flood can therefore remain continuous while its derivative omits earlier dependencies [R2, PDF pp.4–5]. Whether that omission changes a drainage design is the proposed question, not an observed FloodOpt result.')
para(d,'The external SWMM mode detaches exchange forcing [R2, Section 2.5]. Surface gradients may still propagate through other paths, but they do not thereby include the complete response of the external sewer model to a design change. A local drainage abstraction cannot be presented as a fully differentiated sewer network.')
head(d,'Guo and Leitao provide a design and validation precedent')
para(d,'The study uses differentiable flood surrogates to alter urban terrain and building layouts, then evaluates modified designs in the hydraulic model CADDIES [R1, Sections 2–3.4]. This is a clear precedent for testing an optimized design outside its differentiable surrogate. Its conclusion places drainage network construction outside the current scope and identifies drainage placement as future work [R1, Section 6]. That is evidence of a bounded opportunity in that paper; it is not evidence that the whole field lacks drainage optimization.')
head(d,'Water limitation is a physical regime')
para(d,'When every available drop is already removed, more local drainage capacity cannot increase removal during that step. Away from the capacity/availability tie, the direct derivative of removed water with respect to capacity changes from positive to zero. At the tie, the min operation is generally nonsmooth; an AD convention is not mathematical nondeterminism. In a routed, multi-step system, later inflow and changes to other cells can still create future benefit. These distinctions must be measured rather than inferred from a single isolated cell [R2; R8].')

page(d,'Evidence on gradient verification and design')
head(d,'Monnier establishes an older gradient testing precedent')
para(d,'The valid 40-page HAL version is hal-01344008v2, deposited in 2019 for the 2016 journal study. Appendix B, PDF p.35, explicitly describes comparing a directional finite difference with the adjoint directional derivative as the perturbation decreases. It states first-order convergence of the difference, including with adaptive forward time stepping [R3]. This is author-reported validation, not a replication performed here. The paper therefore prevents a general claim that hydraulic adjoints lack derivative checks.')
para(d,'Section 4.4 reports roughness and inflow inverse experiments using synthetic water-level observations. Table 1 also cautions against equating a good fit with perfect parameter recovery: one noisy-data roughness estimate is 0.0096 against a target of 0.05, while others are closer [R3, PDF pp.26–29]. The relevant distinction for FloodOpt is the effect of derivative approximations on an engineering allocation decision, rather than merely reproducing a calibration loss decrease.')
head(d,'Hydrograd supplies a measured reason for regime tests')
para(d,'Hydrograd explicitly compares differentiated and finite-difference gradients. Its Table 1 reports very small discrepancies for some steady/post-peak cases and larger wetting discrepancies, reaching 0.11 in its reported relative measure [R4, PDF p.22]. The manuscript relates wetting behaviour to nonsmooth branch changes. This is not a universal failure rate, and finite differences crossing branches are not an exact derivative reference. It motivates reporting perturbation size, branch activity and one-sided behaviour rather than using one error number to certify a solver.')
head(d,'Aegir prevents a broad infrastructure design claim')
para(d,'Sections 4.2.1–4.2.2 optimize a gate position and a breakwater density field through transient coastal hydrodynamics [R5, PDF pp.11–12]. The topology objective includes a material-volume penalty. This already demonstrates resource-aware differentiable protective design. It does not demonstrate hard budget feasibility merely by using a penalty, nor does it answer the specific urban inlet allocation question.')
para(d,'The wet–dry description needs careful reading: Section 3.3 retains discrete treatment in the physical predictor–corrector while adding a smooth mask for neural corrections [R5, PDF pp.5–6]. It would be inaccurate to describe the entire shoreline physics as globally smooth. No explicit directional finite-difference validation table was identified in the sections inspected; this observation is scoped to that material.')

page(d,'Access limits and attempts to challenge the gap')
head(d,'Close work that remains partially unresolved')
para(d,'Zhang et al is a mandatory comparator because it already combines differentiability and urban drainage optimization [R9]. The publisher abstract/conclusion and author repository identify neural-model MPC with L-BFGS-B. Retrieved surrogate/mpc.py uses TensorFlow GradientTape and supplies objective gradients to SciPy (lines 589–597, 700–709). This is source-code corroboration, not validation of execution or a substitute for the full paper and supplement. The author-linked thesis reaches a copyright acknowledgement and automation restriction; it was not downloaded through that route. Claims of precise speed, validation coverage or missing gradient checks are withheld.')
para(d,'Pujol et al 2024 [R10] is close urban hydraulic inference using friction patches, inflow, gauges and high-water marks. Its institutional abstract was available; the HAL route returned an access challenge and an attempted IRD PDF route returned HTTP 403. Pujol et al 2025 [R11] adds rainfall/infiltration source terms and distributed infiltration inference, according to the publisher preview. HAL was identified but full-text assessment remains open. Souhar and Faure 2011 [R12] also remains access limited. The available 2007 two-dimensional paper carries DOI 10.1007/s10652-007-9028-5; it is a different study and is not substituted for R12.')
head(d,'Targeted supplementary search')
para(d,'On 19 November 2026, supplementary web searches deliberately sought counterexamples: gradient-based stormwater design; adjoint flood mitigation; differentiable inlet optimization; drainage-capacity gradients; and exact-title/DOI searches for close papers. Twelve focused query strings in three retained result logs supplement the earlier wider review. Searches also found older open-channel control and coastal mitigation precedents, reinforcing the rejection of a generic gradient-based flood-control novelty claim. These discovery records were not all fully appraised and do not increase the twelve-comparator assessment count.')
para(d,'The logs preserve returned results and access outcomes, including unrelated hits. The search engine does not expose a stable exhaustive result set, and several exact-term queries were unproductive. No zero-result query is treated as proof of absence. The earlier OpenAlex review and its outstanding full-text queue remain separate; no completed PRISMA flow or updated inclusion count is claimed here.')
head(d,'Meaning of the current gap statement')
para(d,'Among the specifically assessed full texts, we did not identify a controlled experiment linking full-event versus truncated or otherwise approximated drainage gradients to equal-budget permanent capacity allocations and independent hydraulic reevaluation across storms. This is the review team’s bounded synthesis. The four limited records and the wider backlog prevent a strong universal absence claim. If their full texts reveal the same experiment, narrow the question or present a replication and extension.')

page(d,'Proposed experiment and decision criteria')
para(d,'The following is a study design, not a result. Begin with a small surface-routing domain and eligible drainage cells. Optimize continuous capacity only; treat discrete construction placement as a later extension with separate feasibility tests.')
equation(d,'drainage_equation','Here cᵢ is a nonnegative drainage rate in m/s and h* is the available cell depth in m after the other update terms. The removed rate sᵢ is m/s. Sum Aᵢcᵢ has units m³/s; a cost budget instead needs explicitly defined cost coefficients.')
equation(d,'objective_equation','The proposed event objective is dimensionless: h₀ is a fixed reference depth, Aᵢ is cell area, wᵢ is a fixed dimensionless exposure weight, and the timestep sum covers the entire event and recession. Average this objective across the declared design storms. It is a flood-depth proxy, not a damage model.')
head(d,'Separate three questions')
para(d,'1. Is the forward water movement credible? Check equilibrium, wetting/drying, positivity, CFL and a full water ledger including rainfall, boundary exchange and every sink/outfall. Use matched trajectories for derivative comparisons and refine the grid and time discretization separately. A mass-conservative solver can still have inaccurate depths.')
para(d,'2. Is the computed derivative the intended one? On a small float64 case, compare full-event AD with directional finite differences over several perturbation sizes. Start with a fixed, stable timestep schedule to isolate the discrete map. Record active branches and use one-sided slopes at ties. Compare checkpointed full-event AD with uncheckpointed AD, then measure deliberate truncation at several chunk lengths. Test capacity-limited, water-limited and transition regimes. Do not demand a classical smooth Taylor rate at a kink.')
para(d,'3. Does derivative fidelity affect the chosen design? Use identical eligibility, capacity bounds, budgets, starts and training storms. Compare full-event, truncated and any smoothed-gradient variants with uniform, greedy and derivative-free allocations. Report both matched simulation-call and measured wall-time budgets; include backward/recomputation cost and memory. Use repeated starts/seeds, not a single favorable run.')
head(d,'Evaluate a design outside its optimization run')
para(d,'Freeze each feasible design and reevaluate under the same physical sink in a finer or independently implemented evaluator, with held-out storms and roughness/initial-condition perturbations. Report objective reduction, capacity distribution, budget violation, gradient discrepancy, water residual, runtime and uncertainty across runs. If only a refined version of the same code is available, call it refinement testing; reserve independent validation for an actual separate model or observations.')
para(d,'Evidence supports the candidate contribution if approximations measurably alter feasible designs or their reevaluated benefit, and the effect is reproducible. If all variants perform similarly, report that robustness result. Gradient optimization need not beat every baseline, and a local optimum is not a global optimum. Set numerical acceptance criteria from verification pilots before evaluating final designs; do not tune them after seeing the preferred outcome.')

page(d,'Claims and practical scope')
head(d,'Recommended claim now')
para(d,'“Existing studies establish differentiable hydraulics, inlet abstractions and gradient-based flood mitigation. FloodOpt will investigate whether gradient approximations at wetting/drying and water-limited drainage affect budget-constrained capacity allocation and independently evaluated flood reduction. The specific experiment was not identified in the full texts assessed here; close access-limited studies and the wider review remain to be assessed.”')
head(d,'Claims that require new evidence')
para(d,'Reliable end-to-end gradients require implemented, verified differentiation through the chosen event objective. Better drainage designs require feasible, controlled comparisons with declared baselines. Robustness across rainfall requires held-out events. A full urban drainage solver requires network hydraulics and feedback, not only a local removal kernel. None of those conclusions follows from literature review or a successful forward benchmark alone.')
head(d,'A manageable FYP contribution')
para(d,'The minimum useful study is one verified small routed domain, one continuous capacity budget, several drainage regimes, full-event versus truncated gradients, fair baseline allocations, and final physical reevaluation on more than the design storm. The scientific output is the measured relationship between gradient fidelity and decision quality. A new numerical method is optional; a reproducible negative result can still answer the question.')
head(d,'Work before the experiment')
para(d,'The existing review records @torch.no_grad on the principal hydraulic drivers. Those particular paths do not establish end-to-end autograd capability. Audit the actual optimization path before removing or changing annotations; this assessment did not edit hydraulic code. Keep hydraulic verification, derivative verification and design evaluation as separate acceptance gates.')
para(d,'Finish obtaining the exact full texts and supplements of R9–R12 through permitted publisher, library or author routes, then revisit the matrix. Complete forward and backward citation chasing around these comparators and extend the wider indexed review where access permits. These are remaining evidence tasks, not work silently marked complete by this report.')
head(d,'What would overturn the gap')
para(d,'A prior study that jointly compares the same gradient approximations, drainage-capacity constraint, active regimes and independent design-performance outcomes would remove the present novelty argument. A study covering only some elements could justify a narrower replication or extension. A new location, Python implementation or GPU port alone should not be called a demonstrated research gap.')

page(d,'References and evidence locators')
for r in rows:
 p=para(d,r['id']+'  '+r['study']+'. DOI: '+r['doi']+'.')
 p.runs[0].bold=True
 p=para(d,r['locator']);p.paragraph_format.space_after=Pt(7)
 for run in p.runs:run.font.size=Pt(9.5)
para(d,'Repository corroboration for R9: github.com/Zhiyu014/GNN-UDS, surrogate/mpc.py; Git blob 55df8d12551b1bb5fdfcfd5acac1a136c2084643. Source snapshot and API tree are retained. No repository code was executed.')
para(d,'Page numbers refer to the named PDF/manuscript version, except R1 and R7 which use printed journal pages. The machine-readable matrix maps evidence to local extracted text or source URLs. All comparisons are reviewer synthesis, not a formal risk-of-bias scoring instrument.')
d.save(OUT/'FloodOpt_Closest_Work_Comparison.docx')

s=base('FloodOpt research gap argument',short=True)
para(s,'Provisional evidence gap | 19 November 2026 | References use the companion comparison report')
def shorthead(h,t):
 p=para(s,h+' '+t);p.runs[0].text=h+' ';p.runs[0].bold=True;p.add_run(t)
shorthead('Research question.', 'Do gradient approximations near wetting, drying and water-limited drainage change the capacity allocations selected under a fixed budget, and the flood reduction those designs deliver when reevaluated?')
shorthead('What already exists.', 'Inunda describes differentiable, capacity- and water-limited inlet sinks and truncated backpropagation [R2, Sections 2.4–2.5, pp.4–5]. Guo and Leitao optimize urban landscapes through a surrogate and reevaluate designs hydraulically; drainage construction is outside their scope [R1, Sections 3.4 and 6]. Aegir already optimizes coastal protective structures with a material-volume penalty [R5, Section 4.2]. Zhang et al describe neural gradient-based urban drainage MPC [R9, abstract/conclusions and repository]. These precedents rule out broad claims of inventing differentiable flooding, inlet sinks or gradient-based mitigation.')
shorthead('Why this question is credible.', 'Monnier explicitly describes a directional gradient test [R3, Appendix B, PDF p.35]. Hydrograd reports gradient comparisons with larger discrepancies during wetting [R4, Table 1, p.22]. Inunda detaches states between time chunks, so the continuous forward trajectory and the sensitivity graph have different histories [R2]. What remains to be established for FloodOpt is whether these derivative choices materially alter a feasible drainage decision, rather than merely change a calibration loss.')
shorthead('Bounded gap statement.', 'No controlled full-event versus approximated-gradient capacity-allocation study with independent hydraulic reevaluation across storms was identified in the eight full texts specifically assessed here. This is a provisional synthesis, not proof that no such study exists. Four close comparators remain partial or access limited [R9–R12]; the wider literature review is incomplete.')
shorthead('Why it matters.', 'An optimizer can reduce its own objective while exploiting omitted sensitivities or a softened drainage limit. Under a finite budget, this may direct capacity toward the wrong cells or overstate benefit. Conversely, approximate gradients may be sufficient and substantially cheaper. Both outcomes are useful engineering evidence.')
shorthead('Experiment that would answer it.', 'Use a verified routed surface model and a declared continuous capacity budget. Check full-event float64 AD against directional differences, recording branch changes and one-sided slopes at drainage ties. Compare full-event, checkpointed and truncated gradients across capacity-limited, water-limited and transition cases. Optimize with identical constraints, storms and starts; include uniform, greedy and derivative-free baselines with measured compute cost. Freeze designs and reevaluate with a separate hydraulic implementation or explicitly labelled refinement test, including held-out storms. Report budget feasibility, objective reduction, gradient discrepancy, mass balance, positivity, CFL, runtime and variability.')
shorthead('Success and falsification.', 'A reproducible effect of derivative choices on feasible designs or reevaluated benefit supports the proposed contribution. Similar performance is a valid robustness finding. If a close full text already answers the same question, narrow the claim or conduct a replication and extension. No claim of global optimality, complete sewer-network differentiation or field validation is justified yet.')
s.save(OUT/'FloodOpt_Research_Gap_Argument_One_Page.docx')

manifest={'date':'2026-11-19','comparators':12,'targeted_fulltexts':8,'limited_comparators':4,
 'newly_closed_local_assessments':['Monnier2016','Aegir2026'],
 'fulltext_queue_closed':False,'strong_absence_claim_supported':False,
 'status':'Candidate evidence gap; no new numerical experiments',
 'preserves_original_review_counts':True,
 'query_logs':['gap_search_1.json','gap_search_2.json','gap_search_3.json']}
(OUT/'assessment_status.json').write_text(json.dumps(manifest,indent=2))
(OUT/'READ_ME.txt').write_text('FloodOpt focused research gap assessment, 19 November 2026\n\nStart with the one-page PDF, then the comparison report.\nThe CSV and JSON preserve the same 12-comparator matrix with locators.\nEight full texts were targeted for assessment; four comparators remain partial/access limited.\nThis does not close the wider systematic review or establish universal novelty.\nNo hydraulic code was modified and no new simulations were run.\nSearch/access evidence and reproducible document builder are in ../working; source snapshots are in ../sources.\nOriginal review counts were not overwritten; this is a separate assessment amendment.\n')
print('Built two DOCX documents, 12-row evidence matrix and status record')
