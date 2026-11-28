"""Build the plain black-and-white PDF assessment from measured JSON results.

Use the bundled Codex Python runtime (reportlab and pypdfium2), not the
FloodOpt environment. The hydraulic experiments themselves use FloodOpt's venv.
"""
from pathlib import Path
import json
import hashlib
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import inch
import pypdfium2 as pdf

P=Path(__file__).resolve().parent
R=json.loads((P/"results.json").read_text())
styles=getSampleStyleSheet()
for name in ["Normal","BodyText","Title","Heading1","Heading2"]:
    styles[name].textColor=colors.black
styles["BodyText"].fontName="Helvetica"
styles["BodyText"].fontSize=10
styles["BodyText"].leading=13
styles["BodyText"].spaceAfter=7
styles["Title"].fontName="Helvetica-Bold"
styles["Title"].fontSize=21
styles["Title"].leading=25
styles["Heading1"].fontSize=14
styles["Heading1"].leading=18
styles["Heading2"].fontSize=11
styles["Heading2"].leading=14
small=ParagraphStyle("Small",parent=styles["BodyText"],fontSize=8.5,leading=11)
elements=[]
def p(text):elements.append(Paragraph(text,styles["BodyText"]))
def h(text):elements.append(Paragraph(text,styles["Heading1"]))
def table(headers,rows,widths):
    content=[[Paragraph(str(t),small) for t in headers]]
    content += [[Paragraph(str(t),small) for t in row] for row in rows]
    t=Table(content,colWidths=widths,repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#eeeeee")),
        ("GRID",(0,0),(-1,-1),.4,colors.HexColor("#cccccc")),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
        ("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6)]))
    elements.extend([t,Spacer(1,9)])
def picture(name):
    from PIL import Image as PILImage
    im=PILImage.open(P/name);width=(5.8 if name=="same_model_refinement.png" else 6.8)*inch;height=width*im.height/im.width
    elements.extend([Image(str(P/name),width=width,height=height),Spacer(1,7)])
def footer(canvas,doc):
    canvas.setFont("Helvetica",8);canvas.drawRightString(7.9*inch,.32*inch,
        "FloodOpt | 28 November 2026 | "+str(doc.page))

elements.append(Paragraph("FloodOpt hydraulic verification progress",styles["Title"]))
p("28 November 2026. First implementation batch for the outstanding hydraulic and differentiability work. All 26 automated tests passed, including the original 10 checks and 16 new checks. Historical code and paper-result folders were preserved.")
h("Differentiable routing and water limited drainage")
p("A separate CPU float64 2D solver now retains the event computation graph. It supports the three existing inertial schemes, nonuniform terrain, closed walls, nonnegative rainfall and capacity-limited local drainage. Rainfall and capacity are depth rates in m/s; face discharge is m<super>2</super>/s; cell volumes are m<super>3</super>. This is a surface sink abstraction, not a sewer network.")
p("Each fixed step adds rainfall, routes shared-face discharges, then removes min(capacity times step, available depth). Removed water is recorded in a volume ledger. The objective is the time average of spatial mean squared post-step depth, in m<super>2</super>. Its complete-event gradient is distinct from a final-depth-only gradient.")
g=R["gradients"];best=min(g["directional_checks"],key=lambda x:x["relative_error"])
table(["Measured check","Result"],[
["Best central difference versus AD relative directional error",f'{best["relative_error"]:.3e}'],
["Maximum gradient-experiment water residual",f'{g["maximum_water_residual_m3"]:.3e} m<super>3</super>'],
["Smallest depth in that experiment",f'{g["minimum_depth_m"]:.5f} m'],
["Maximum gravity-wave CFL in that experiment",f'{g["maximum_cfl"]:.5f}']], [4.7*inch,2.1*inch])
picture("gradient_checks.png")
p("Detaching states every 5, 20 or 50 steps changed the gradient vector by "+
", ".join(f'{100*x["relative_gradient_difference"]:.1f}%' for x in g["truncation"])+
", respectively, while final depths and the complete-event loss were unchanged. These are relative vector-norm differences on one small event, not percentages of lost flood protection. Drainage allocation consequences have not yet been tested.")

elements.append(PageBreak())
h("Independent analytical check with two active directions")
p("The new closed-wall experiment uses a small-amplitude standing wave over a flat bed. The leading-order analytical solution is h = H + A cos(k<sub>x</sub>x) cos(k<sub>y</sub>y) cos(omega t), with k<sub>x</sub> = k<sub>y</sub> = pi/L and omega<super>2</super> = gH(k<sub>x</sub><super>2</super> + k<sub>y</sub><super>2</super>). Both discharge directions are active.")
p("The domain is 100 m by 100 m, H = 1 m, A = 0.0001 m and the event lasts 8 s. Roughness is zero to test the inviscid limit. The nominal timestep is 0.2 dx/sqrt(2gH), held fixed except for the final shortened step. The actual gravity-wave CFL stays below the configured 0.7 limit.")
wave=R["analytical_2d"]["runs"]
table(["Grid","Cell length","Depth RMSE","RMSE / initial amplitude"],[
[f'{r["cells_per_axis"]} by {r["cells_per_axis"]}',f'{r["cell_size_m"]:g} m',
 f'{r["rmse_m"]:.3e} m',f'{100*r["rmse_over_initial_amplitude"]:.3f}%'] for r in wave],
 [1.3*inch,1.2*inch,1.7*inch,2.6*inch])
picture("analytical_2d_wave.png")
p("Error decreases across all three grids. The reference comes from the linearized equations rather than a second run of this solver; the very small amplitude suppresses nonlinear terms. This is evidence for the small-amplitude 2D wave limit. It does not validate nonlinear urban flooding, wetting fronts, sewer surcharge or field performance.")
h("Saturation and the gradient at a switch")
p("An isolated 0.02 m cell drained for 0.1 s reaches its water-availability limit at capacity 0.2 m/s. Extra capacity then removes no extra water. The remaining-depth response has different left and right slopes at the tie; for the squared final-depth objective, both first derivatives reach zero. A switch does not imply mathematical nondeterminism.")
p("The unit tests also check exact single-cell removal, rainfall drained in the same step, dry-face finite gradients, central finite differences for capacities and roughness, water accounting on mixed wet/dry cells and fixed-step CFL rejection.")

elements.append(PageBreak())
h("What the grid refinement discrepancy means")
p("Two new local-inertial runs at 2.5 m and 1.25 m spacing, using CFL 0.2, provide a same-model numerical comparison. Earlier CFL 0.2 profiles are compared with the 1.25 m result at their cell centres. This separates a same-model refinement question from agreement with the full-equation Hunter wave.")
picture("same_model_refinement.png")
same=R["same_model_refinement"]
p("Against the fine local-inertial run, RMSE falls from "+
f'{same["runs"][0]["same_model_rmse_m"]:.4f} m at 200 m spacing to {same["runs"][-1]["same_model_rmse_m"]:.4f} m at 5 m. '+
f'The 2.5 m versus 1.25 m reference sensitivity is {same["fine_reference_sensitivity_rmse_m"]:.4f} m. '+
"The fine solution is still a numerical reference, interpolation affects the comparison, and no exact convergence order is claimed. The nonmonotone full-equation reference errors are not evidence on their own of a broken refinement process.")
h("2012 stability discrepancy remains open")
p("Six controlled runs varied the inlet pressure-gradient distance (12.5 or 25 m) and CFL (0.4, 0.7 or 0.9). All completed; none showed a final wet-profile surface increase above 1 mm. The donor limiter was inactive in all six. Thus limiter activity does not explain away the missing severe oscillations in these runs. Final profiles do not exclude transient oscillations; historical boundary/time integration details and a full dynamic comparison remain unresolved.")
h("Review and the next acceptance gates")
p("Independent code review caught a zero-duration endpoint caused by floating-point ceil(0.07/0.01). It was reproduced by a failing regression, then fixed by omitting nonadvancing tail intervals; the wet gradient and dry execution now pass. A separate earlier regression caught and corrected the new centered/upwind wall-neighbour stencil.")
p("Still pending: genuinely nonlinear 2D and independent full-dynamic validation; the missing original Glasgow/North Greenwich inputs; the 2012 discrepancy; broader gradient tests near moving wet/dry switches; and feasible drainage allocation compared with baselines and held-out storms. Fixed-step gradients do not include adaptive timestep sensitivities.")
p("<b>Run:</b> .venv/bin/python -B run_remaining_verification.py<br/>"+
"<b>Evidence:</b> results.json, automated_tests.txt, six CSV tables, fine-grid NPZ profiles and four PNG plots in benchmarks/remaining_work. Results demonstrate a verified first batch, not completion of the whole hydraulic solver.")

target=P/"FloodOpt_Hydraulic_Verification_Progress.pdf"
doc=SimpleDocTemplate(str(target),pagesize=(8.5*inch,11*inch),leftMargin=.65*inch,
 rightMargin=.55*inch,topMargin=.55*inch,bottomMargin=.6*inch,
 title="FloodOpt hydraulic verification progress",author="FloodOpt project")
doc.build(elements,onFirstPage=footer,onLaterPages=footer)
render=P/"report_render";render.mkdir(exist_ok=True)
d=pdf.PdfDocument(target)
for i,page in enumerate(d):
    page.render(scale=1.4).to_pil().save(render/f"page-{i+1}.png")
manifest={"report_pages":len(d),"automated_test_log":(P/"automated_tests.txt").read_text().splitlines()[-4:],
    "sha256":{str(f.relative_to(P)):hashlib.sha256(f.read_bytes()).hexdigest() for f in P.iterdir()
    if f.is_file() and f.suffix in (".json",".csv",".npz",".png",".pdf") and f.name!="verification_manifest.json"}}
(P/"verification_manifest.json").write_text(json.dumps(manifest,indent=2))
print(target)
print("PDF pages:",len(d))
