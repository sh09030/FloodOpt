FloodOpt hydraulic surface core 1.0
=================================
Supported release: local-inertial 2D surface hydraulics, not a full sewer system or universal flood predictor.
Read HYDRAULIC_CORE_RELEASE.pdf and SUPPORTED_SCOPE.json before interpreting accuracy.

Run from /Users/mac/Desktop/FYP/FloodOpt:
  .venv/bin/python -B hydraulic_solver.py --demo
  .venv/bin/python -B hydraulic_solver.py --scenario benchmarks/solver_release/demo/scenario.json --output benchmarks/solver_release/my_case
  .venv/bin/python -B run_solver_release.py
  .venv/bin/python -B -m unittest discover -v

Primary files:
  hydraulic_solver.py: documented JSON/demo entry point and exports.
  differentiable_hydraulics.py: differentiable engine and Boundary type.
  reference_swe.py: independent flat/inviscid full-SWE Rusanov comparator, NOT the historic Roe model.
  test_solver_release.py: release acceptance and regression cases.
  run_solver_release.py: all automated acceptance experiments.
  benchmarks/solver_release/baseline: preserved prior prototype.

Units:
  bed, initial water depth, absolute stage: metres.
  cell_size: metres; duration, dt and forcing times: seconds.
  n: Manning roughness in s m^(-1/3), scalar or terrain-shaped array.
  source and capacity: m/s. Convert cell drainage Q in m3/s using capacity=Q/(cell_size**2).
  Boundary discharge: outward-positive m2/s; negative means inflow, positive means outflow.
  qx/qy: m2/s; budget volumes: m3; loss: m2.
  Arrays: row 0 is bottom; column 0 is left.

Boundary configuration:
  {"left":{"kind":"stage","value":0.3}}
  {"left":{"kind":"discharge","value":-0.01},"right":{"kind":"open"}}
  Missing edges are closed. Stage edges may flow in or out. Open edges only let existing outgoing flow leave; they are not free-draining fixed-zero stages or nonreflecting radiation boundaries.
  Values may be constant or {"times":[0,60,120],"values":[0.1,0.2,0.1]}.
  JSON time series are scalar and piecewise linear with constant extrapolation.
  Python Boundary values may be finite scalars, edge-length tensors or pure callables.
  Use all forcing breakpoints in output_times with custom callbacks; CLI includes its series knots automatically.

Geometry and sources:
  bed is a finite nested array. initial, n, source and capacity accept scalars or matching arrays.
  active is a matching boolean or 0/1 array, with at least one active cell.
  Inactive cells have no flow exchange, receive no rain, and contribute no loss. Nonzero initial water there is rejected.
  Local drainage removes water after rain and routing, capped by availability; no receiving-pipe head, backwater or momentum sink is represented.

Differentiation:
  Fixed timestep example:
    result=simulate(bed,initial=h,capacity=c,dt=.1,duration=10,friction_mode="vector")
    gradient,=torch.autograd.grad(result.loss,c)
  Adaptive planning / frozen replay:
    with torch.no_grad():
        pilot=simulate(bed,initial=h,capacity=c,dt=2,duration=10,adaptive=True,friction_mode="vector")
    result=simulate(bed,initial=h,capacity=c,duration=10,timestep_schedule=pilot.schedule,friction_mode="vector")
  Scenario replay rejects schedules crossing any known forcing knot; it never silently splits them.
  Hold the schedule fixed for finite differences too. This is not differentiation of the adaptive controller.
  Hard switches are piecewise differentiable; exact ties need one-sided interpretation.
  truncate_every is experimental: it preserves the forward event but drops cross-chunk sensitivity paths.
  store_history=False reduces saved outputs, not the backward graph required by full-event differentiation.
  CLI defaults to adaptive/vector; the low-level API retains fixed/component defaults for backward compatibility.

Diagnostics:
  Check water_budget.csv, summary.json and timestep_schedule.json.
  residual = storage-initial-rainfall+drainage-net_boundary-roundoff_added.
  Positive net_boundary means inflow. Roundoff additions are explicit, not hidden storage.
  CFL uses the gravity-wave bound of the local-inertial equations, including sampled active stage, rain, and routed depth before drainage.
  final_max_froude_wet_cells uses h>=1 mm and is a final-state diagnostic, not a maximum over the full event.
  Numerical stability and mass conservation do not establish high-Froude accuracy.
  q-upwind agreement may include its known persistent discretization term; it is an experimental comparison option.

Release limits:
  Flat/inviscid numerical full-SWE reference is checked against analytical Ritter flow, but remains a first-order diffusive numerical reference.
  Low-Froude mound results support that bounded experiment. Dry disk results expose large high-Froude discrepancies.
  Historical 2012 oscillations, original Glasgow/North Greenwich data and full historical Roe/diffusive comparisons remain open.
  Optimizer, cost budgets, allocation baselines and held-out-event design evaluation follow this hydraulic release.
