# Hydraulic benchmark implementation plan

Approved sequence on 19 November 2026.

1. Parameterize the existing Bates Test 1 run without changing default results. Run six published spacings with CFL targets 0.7, 0.4 and 0.2. Export profiles, budgets, timing and errors.
2. Add a separate terrain-capable 1D core with conserved shared-face flow, stage/discharge boundaries, donor limiting, drying and selectable Bates, q-upwind, q-centered and diffusive schemes. Verify flat regression, terrain rest, mass and wet/dry behaviour.
3. Extract and execute Bates Tests 2–3 and 2012 idealized cases with independent reference profiles.
4. Extract and execute the 2013 four applicability cases. Record discrepancies and reference limitations.
5. Implement and verify a 2D extension. Investigate the exact original urban inputs and record data availability before claiming urban replication.
6. Deliver one executable suite with outputs and an assessment of all completed and pending comparisons.

Decisions
- Existing closed-strip entry point and historic output folders remain usable.
- Historical settings not established by the papers will be identified as FloodOpt choices.
- A failed run is recorded with diagnostics, rather than silently changing its requested scheme or CFL.
- Comparisons with the full shallow-water reference measure both numerical and model-form effects.

Progress
- Completed 18 Test 1 grid/CFL runs, including the corrected negligible-tail boundary diagnostic.
- Completed 67 idealized paper comparisons and ten automated solver checks.
- Implemented 2D staggered flow and executed two 32×240 plane-wave cases plus synthetic verification.
- Original Glasgow/North Greenwich inputs were not found in local files or checked public sources. The official downloadable distribution contains Buscot examples.
- 2012 severe oscillation behaviour remains a measured disagreement. Historical full-dynamic Roe and complete fine-grid diffusive comparisons remain outstanding.

Review
- Corrected the diffusive low-gradient flux to match the small-slope regularization used in its timestep estimate.
- Added rejection of nonpositive or nonfinite 2D timestep controls and revalidation of time-dependent source values.
- Added a small-perturbation diffusion regression and a nonadvancing-time guard regression.
