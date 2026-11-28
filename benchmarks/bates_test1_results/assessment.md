# Bates Test 1 · FloodOpt comparison

Run from FloodOpt with `.venv/bin/python bates_test1.py`. This writes the final profile, per-step budget, metrics and plot beside this assessment. See [FAR-01](../FAR-01_Bates2010_Test1.md) for the analytical derivation and publication references.

## Setup

The run uses the published baseline of 50 m spacing, 3,600 s duration, Manning n = 0.03 s/m^(1/3), and analytical wave velocity u = 1 m/s. The bed datum is zero, so numerical stage equals water depth. The 100-cell domain starts dry with zero face discharge. The upstream face is forced by the corrected Hunter analytical stage, sampled at each step midpoint. The boundary-to-centre pressure gradient uses a 25 m spacing. Incoming flow is computed from that stage using the shared momentum update. It is free to differ from the exact analytical inflow.

FloodOpt choices for unspecified historical settings are a 5,000 m domain, unit width, a closed downstream face, gravity 9.81 m/s², adaptive CFL target 0.7, and a 1 s dry-start step. The last cell remains dry in the final profile. The advancing wave is well short of the downstream boundary at the reporting threshold. Time steps use current cell depths and an upper bound on the rising boundary depth across each step. The final step ends at exactly 3,600 s. Dry faces have zero flux when both adjacent depths are zero. A donor limiter can reduce outgoing flux to available storage while preserving the shared-face balance. It activated zero times in this run.

## Results at 3,600 s

| Measure | Result |
|---|---:|
| Cell-centre stage RMSE, all 100 cells | 0.017811 m |
| Stage RMSE where either profile is at least 1 mm deep, 73 cells | 0.020846 m |
| Largest absolute cell-centre stage discrepancy | 0.068849 m at x = 3,625 m |
| Last cell centre at or above 1 mm depth | 3,625 m |
| Continuous analytical zero-depth front | 3,600 m |
| Numerical storage per metre of width | 5,954.353435 m² |
| Continuous analytical storage per metre of width | 5,996.666295 m² |
| Signed storage difference against the analytical solution | −0.7056% |
| Maximum absolute mass-balance residual over the run | 2.73 × 10⁻¹² m² |
| Maximum absolute mass-balance residual / final cumulative inflow | 4.58 × 10⁻¹⁶ |
| Max gravity-wave CFL bound | 0.7000 |
| Accepted steps | 412 |
| Smallest accepted step, including final trim | 0.718923 s |
| Smallest step other than the first and last | 7.244316 s |
| Largest step | 18.818616 s |

RMSE uses pointwise analytical stage at each selected cell centre. The union mask shows the effect of including downstream cells where both profiles are effectively dry. Mass balance uses storage minus cumulative numerical net inflow, with storage initially zero, zero downstream outflow, and zero roundoff correction. The signed storage difference uses the exact integral of the continuous reference. It compares two different solutions and is distinct from the numerical conservation residual.

## Assessment

The profiles agree closely across most of the wetted reach. The numerical profile is shallower through much of the downstream wetted reach, then extends slightly beyond the analytical front. At x = 3,625 m it retains 0.06885 m of water where the analytical profile is dry. The 25 m offset compares a thresholded cell centre to a continuous front and should be read in light of the 50 m spacing. A smaller trace at x = 3,675 m falls below the 1 mm reporting threshold.

Bates et al. report 0.03 m RMSE and −1.25% volume difference for their adaptive inertial baseline (Table 1, p. 37). This independent implementation measures 0.0178 m across the full domain and 0.0208 m on the wet union. The historical boundary discretization, dry-cell settings and error mask remain unconfirmed, so these results cannot establish reproduction of the published RMSE or superiority to it. The omitted advective momentum term and spatial and temporal discretization can all contribute to disagreement. This single baseline run does not isolate their contributions.

[Comparison plot](profile_comparison.png) · [Cell-centre profiles](profile.csv) · [Step-by-step water budget](water_budget.csv) · [Metrics](metrics.json)
