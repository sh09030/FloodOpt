"""Render the hydraulic core release report from measured acceptance results."""
from pathlib import Path
import json
import hashlib
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,PageBreak,Preformatted
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from PIL import Image as PILImage
import pypdfium2 as pdf

P=Path(__file__).resolve().parent;ROOT=P.parents[1]
r=json.loads((P/"results.json").read_text())
styles=getSampleStyleSheet()
for name in ("Title","Heading1","Heading2","BodyText","Normal"):
    styles[name].textColor=colors.black
styles["Title"].fontName="Helvetica-Bold";styles["Title"].fontSize=22;styles["Title"].leading=26
styles["BodyText"].fontSize=10;styles["BodyText"].leading=13;styles["BodyText"].spaceAfter=7
styles["Heading1"].fontSize=14;styles["Heading1"].leading=18
styles["Heading2"].fontSize=11;styles["Heading2"].leading=14
small=ParagraphStyle("Small",parent=styles["BodyText"],fontSize=8.7,leading=11)
mono=ParagraphStyle("Code",parent=small,fontName="Courier",fontSize=8.3,leading=11)
story=[]
def p(t):story.append(Paragraph(t,styles["BodyText"]))
def h(t):story.append(Paragraph(t,styles["Heading1"]))
def image(name,width=6.7):
    im=PILImage.open(P/name);w=width*inch
    story.extend([Image(str(P/name),width=w,height=w*im.height/im.width),Spacer(1,7)])
def table(head,rows,widths):
    items=[[Paragraph(str(x),small) for x in head]]
    items.extend([[Paragraph(str(x),small) for x in row] for row in rows])
    t=Table(items,colWidths=[x*inch for x in widths],repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#eeeeee")),
        ("GRID",(0,0),(-1,-1),.4,colors.HexColor("#cccccc")),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),5),
        ("BOTTOMPADDING",(0,0),(-1,-1),5)]))
    story.extend([t,Spacer(1,8)])
def footer(c,d):
    c.setFont("Helvetica",8);c.drawRightString(7.9*inch,.3*inch,"FloodOpt hydraulic core 1.0 | 28 November 2026 | "+str(d.page))

story.append(Paragraph("FloodOpt hydraulic core release",styles["Title"]))
p("28 November 2026. Acceptance passed for the declared local-inertial surface-hydraulics scope. This is the hydraulic foundation for the next optimization stage, not a full sewer-network model or a universal field-validated flood predictor.")
h("What is complete in this release")
table(["Capability","Implemented and checked"],[
["Surface flow","Square-cell 2D terrain routing, wetting/drying, shared-face conservative exchange and donor limiting."],
["Boundaries","All four edges support closed walls, prescribed absolute stage, outward-positive unit-width discharge or outflow-only open conditions."],
["Physical fields","Spatial Manning roughness, inactive impermeable cells, rainfall and capacity-/water-limited local drainage."],
["Friction","Vector-magnitude friction for multidirectional flow; component mode retained for historical compatibility."],
["Time and gradients","Adaptive forward steps; fixed steps or frozen adaptive schedule replay for parameter gradients. Controller derivatives are not claimed."],
["Execution","JSON scenario entry point, demo, saved fields, volume ledger, timestep schedule and diagnostic plots."]],[1.35,5.35])
p("<b>All 54 automated tests passed.</b> The earlier 26 checks remain green. New tests cover boundary orientation and signs, limited outflow, masked water accounting, exact diagonal steady flow, vector roughness gradients, adaptive replay, pure time-series forcing and the independent reference.")
image("demo/scenario_results.png",6.5)
d=r["demo"];b=d["final_water_ledger"]
p(f'The synthetic 120 s terrain demonstration completed in {d["steps"]} updates. Maximum checked CFL was {d["max_cfl"]:.5f}; maximum absolute volume residual was {d["max_mass_residual_m3"]:.3e} m<super>3</super>. Final storage was {b["volume_m3"]:.6f} m<super>3</super>, from {b["rainfall_m3"]:.6f} rainfall plus {b["net_boundary_m3"]:.6f} net boundary input minus {b["drained_m3"]:.6f} drainage. This demonstrates integrated operation, not urban predictive accuracy.')

story.append(PageBreak())
h("Nonlinear two dimensional hydraulic comparison")
p("A separate NumPy finite-volume implementation solves the full shallow-water equations on a flat, frictionless bed using a first-order Rusanov flux and reflective walls. It shares no hydraulic update code with the production solver. Its numerical diffusion remains part of the reference uncertainty; it is not the historical Roe solver.")
p("Two 50 m by 50 m domains were run for 3 s at 24, 48 and 96 cells per axis. The wet mound starts at h = 0.3 + 0.15 exp[-(x<super>2</super>+y<super>2</super>)/40] m about the centre. The dry disk starts with 0.3 m inside radius 7 m and zero outside. Both activate flow in two directions.")
rows=[]
for v in r["nonlinear_2d"]["runs"]:
    rows.append([v["case"].replace("_"," "),f'{v["cells_per_axis"]} x {v["cells_per_axis"]}',
        f'{1000*v["same_grid_full_swe_rmse_m"]:.3f}',f'{1000*v["wet_union_rmse_m"]:.3f}',
        f'{v["final_max_froude_wet_cells"]:.3f}'])
table(["Case","Grid","Domain RMSE mm","Wet-union RMSE mm","Final max wet-cell Fr"],rows,[1.25,.9,1.4,1.55,1.6])
image("nonlinear_2d.png",6.4)
p("For the finest wet-mound run, domain RMSE was 2.443 mm, or 1.63% of its initial 0.15 m amplitude; maximum depth difference was 20.497 mm. The declared mild-case gate was domain RMSE below 15% of that amplitude. Reference sensitivity between 48 and 96 cells, sampled on the coarser grid, was 0.816 mm.")
p("<b>The dry stress case is an accuracy limitation.</b> Its finest-grid wet-union RMSE was 57.397 mm and maximum depth difference was 192.029 mm. Local wet-cell Froude numbers exceeded one substantially. Mass conservation and CFL compliance did not prevent model-form disagreement. Do not use this release to claim accurate rapid dam-break or general high-Froude inundation.")

story.append(PageBreak())
h("Equations and differentiated trajectory")
image("flux_equation.png",4.8)
p("Here eta = z+h, q is discharge per unit width, h<sub>f</sub> is the nonnegative flow depth over a face, and the old transverse flow is interpolated to collocate the vector norm. The numerator history is the selected Bates, q-centered or experimental q-upwind combination. A dry face has zero flow. The zero-friction branch avoids an undefined zero-over-zero ratio at negligible water traces.")
image("depth_equation.png",6.4)
p("Rain is added before routing. A common donor factor limits all outflows from a cell to its available water. Drainage is applied after routing and cannot remove more water than remains. It is a local water sink; receiving-pipe pressure, surcharge and momentum extraction by a sewer are not represented.")
image("loss_equation.png",4.4)
p("The objective is the time average of spatial mean squared post-step depth over active cells, with units m<super>2</super>. It is a flood-depth proxy rather than a monetary damage function.")
g=r["boundary_replay_gradients"];best=min(x["relative_difference"] for x in g["checks"])
table(["Frozen adaptive schedule experiment","Measured result"],[
["Conditions","Time-varying inlet stage, open outlet, terrain, blocked cells, rain and capacity field."],
["Pilot versus gradient replay final depth","Exactly equal in this measured case."],
["Best relative directional AD / central-difference discrepancy",f'{best:.3e}'],
["Maximum volume residual during replay",f'{g["max_mass_residual_m3"]:.3e} m<super>3</super>']],[4.8,1.9])
p("Plan adaptive steps with torch.no_grad(), then pass pilot.schedule as timestep_schedule for gradients and finite differences. Adaptive execution rejects gradient-bearing parameters when gradients are enabled, rather than silently treating its controller as differentiated. Hard switches remain piecewise differentiable; branch ties require one-sided interpretation.")
h("Boundary and time conventions")
p("Discharge is outward-positive; stage is absolute elevation with a half-cell gradient. Open conditions permit outflow only and are not radiation boundaries. CLI forcing knots are honored; pure custom callbacks need explicit breakpoints. CLI uses adaptive/vector defaults; the low-level API retains fixed/component defaults.")

story.append(PageBreak())
h("Independent reference and reproducibility")
image("reference_ritter.png",5.5)
p("The full-SWE comparator was first checked against the analytical dry-bed Ritter solution, independently of the local-inertial solver. Wet-union RMSE decreased from 15.495 mm at 0.5 m cells to 10.288 mm at 0.25 m cells. Both runs retained nonnegative depths and recorded zero measured volume residual. This verifies a known reference problem; it does not make the 2D numerical comparator exact.")
h("Commands from the FloodOpt folder")
story.append(Preformatted(".venv/bin/python -B hydraulic_solver.py --demo\n.venv/bin/python -B run_solver_release.py\n.venv/bin/python -B -m unittest discover -v",mono))
p("For a custom scenario, use --scenario path/to/scenario.json and --output path/to/results. The saved demo/scenario.json is a working template. Terrain and spatial fields are nested arrays; CLI scalar forcing tables use times/values lists. A scenario-file roundtrip was executed and its output matched the built-in demonstration.")
h("Review and compatibility")
p("Independent review identified incompatible initial closed-edge flux entering momentum stencils and inactive stage cells incorrectly restricting CFL. Both were reproduced and fixed with regression checks. A zero-friction tiny-depth safeguard and a dry Froude-reporting warning were also tested and corrected. Prior scripts, papers, historical output folders and a snapshot of the preceding prototype were preserved.")
h("Acceptance boundary and remaining research work")
p("This release finishes the supported surface engine and its declared acceptance suite. Historical Glasgow/North Greenwich replication still requires original processed terrain, forcing and comparison fields; the 2012 oscillation mismatch and full historical Roe/diffusive comparisons remain open. No field calibration, sewer-network hydraulics or general high-Froude accuracy is claimed.")
p("The next FYP phase is constrained capacity allocation, fair allocation baselines, held-out storms and evaluation of full versus approximate gradients. Those are research/optimization tasks after this hydraulic release. The full-SWE reference remains a benchmark utility, not a replacement terrain solver.")
p("<b>Source and evidence record:</b> results.json; automated_tests.txt; CSV tables; six nonlinear NPZ fields; the demo scenario and water ledger; SUPPORTED_SCOPE.json; READ_ME.txt; REVIEW_LEDGER.txt. Numerical flux background: Clawpack Riemann Book, Shallow Water Approximate Solvers, https://www.clawpack.org/riemann_book/html/Shallow_water_approximate.html. Hydraulic formulation background: Bates et al. (2010), DOI 10.1016/j.jhydrol.2010.03.027; de Almeida et al. (2012), DOI 10.1029/2011WR011570; de Almeida and Bates (2013), DOI 10.1002/wrcr.20366.")

target=P/"HYDRAULIC_CORE_RELEASE.pdf"
doc=SimpleDocTemplate(str(target),pagesize=(8.5*inch,11*inch),leftMargin=.65*inch,rightMargin=.65*inch,
                     topMargin=.5*inch,bottomMargin=.55*inch,title="FloodOpt hydraulic core release",author="FloodOpt project")
doc.build(story,onFirstPage=footer,onLaterPages=footer)
render=P/"report_render";render.mkdir(exist_ok=True)
pages=pdf.PdfDocument(target)
for i,page in enumerate(pages):
    page.render(scale=1.4).to_pil().save(render/f"page-{i+1}.png")
print(target)
print("Report pages:",len(pages))
