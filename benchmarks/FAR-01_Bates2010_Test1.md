# FAR-01 · Bates (2010) Test 1 benchmark specification

**Case:** Non-breaking flood wave advancing over an initially dry horizontal plane.  
**Status:** Analytical benchmark specified. Exact reproduction of the published LISFLOOD-FP run requires its original numerical inputs or equivalent configuration records.

## Analytical reference and assumptions

Use the constant-velocity travelling wave of Hunter et al. (2005), §3.1, p. 980, Eqs. (3.1)–(3.5). The reference assumes one-dimensional flow on a flat bed, uniform Manning roughness and a constant positive depth-averaged velocity u in the wetted region. Under that assumption the full shallow-water continuity equation reduces to h_t + u h_x = 0, and the momentum equation reduces to h_x = −n²u²/h^(4/3). Integrating with zero depth at the moving front x = ut gives the following expressions. The same conditions are explicit in de Almeida et al. (2012), pp. 6–7, Eqs. (45)–(51), and de Almeida & Bates (2013), §5.3, pp. 4841–4842, Eqs. (23)–(26).

| Quantity | Reference expression |
|---|---|
| Depth, for x ≥ 0 and t ≥ 0 | h_ref(x,t) = [max(0, (7/3)n²u²(ut − x))]^(3/7) |
| Initial depth and unit-width discharge in the domain | h(x,0) = 0 and q(x,0) = 0 |
| Upstream boundary at x = 0 | Prescribed stage η(0,t) = z_b + [(7/3)n²u³t]^(3/7), with constant bed elevation z_b |
| Reference unit-width discharge | q_ref(x,t) = u h_ref(x,t). This follows from the analytical solution. Bates describes depth forcing at x = 0. |
| Wetting-front position | x_front(t) = ut |
| Reference storage per unit width, for a domain containing the full wetted region | ∫ h_ref dx = (7/10) ut h_ref(0,t), in m² |

**Equation check.** Bates Eq. (15), p. 36, prints the outer exponent as 7/3. The Hunter derivation and both later papers give 3/7. Bates also prints u³ multiplying the whole (x − ut) term. The general expression uses u² multiplying (ut − x), with u³ appearing in the upstream stage expression when x = 0. This coefficient difference is numerically immaterial at the published u = 1 m/s. The zero-depth front sets the integration constant to zero for the initially dry reference. With the baseline values at 3,600 s, the corrected expression gives an upstream depth of **2.379629 m**, a front at **3,600 m**, and **5,996.666295 m²** of storage per unit width. The upstream depth is consistent with the scale of Bates Fig. 1. The literal printed exponent gives about 112 m.

The reference satisfies the full primitive-variable shallow-water equations under its constant-u assumption. The Bates numerical model drops advective momentum transport in the discharge formulation. A difference between the numerical and analytical profiles can therefore include model-form error as well as discretization error. Bates notes this distinction on p. 36.

## Published numerical experiment

| Item | Verified setting and locator |
|---|---|
| Geometry | Horizontal plane (bed slope zero), 1D propagation in x. Fig. 1 displays x = 0–5,000 m. That axis establishes the comparison window. |
| Baseline | u = 1 m/s, Manning n = 0.03 s/m^(1/3), Δx = 50 m, final time T = 3,600 s. Bates pp. 36–37, Fig. 1 and Table 1. |
| Inertial solver | Continuity Eq. (3), semi-implicit friction Eq. (11), adaptive timestep Eq. (14). Bates pp. 34–36 and Fig. 1. For Eq. (14), Δt_max = α Δx / √(g h), with a general α range of 0.2–0.7. |
| Diffusive comparisons | Fixed flow-limited variant with Δt = 1 s, Eqs. (2)–(4), and adaptive diffusive variant, Eqs. (2), (3), (5). Bates Fig. 1, p. 36. |
| Grid sweep | Δx = 5, 10, 25, 50, 100, 200 m, with n = 0.03. Bates Fig. 2 and Table 2, p. 37. Fig. 3, p. 38, reports timestep evolution for the same sweep. |
| Roughness sweep | n = 0.01, 0.03, 0.06, 0.09 s/m^(1/3) at Δx = 50 m. Recompute the analytical stage and depth profiles for each n. Bates Fig. 4, p. 38, and Table 3, p. 39. |

## Published comparison targets

Compare the final water-surface profile against the analytical curve at T = 3,600 s. Supplement the profile with elevation RMSE, signed volume error against the analytical solution, and minimum timestep. Runtime is hardware dependent. Table 1 reports these baseline results:

| Δx = 50 m, n = 0.03 | RMSE (m) | Signed volume error (%) | Minimum Δt (s) | Runtime (min) |
|---|---:|---:|---:|---:|
| Adaptive diffusive | 0.06 | +1.27 | 0.15 | 0.33 |
| Adaptive inertial | 0.03 | −1.25 | 7.25 | 0.02 |

Tables 2 and 3 provide the grid and roughness comparisons. For the inertial grid sweep, reported RMSE values in ascending resolution spacing are 0.07, 0.065, 0.05, 0.03, 0.05 and 0.11 m. The 5 m minimum inertial timestep is internally inconsistent in the paper: Table 2 gives **0.73 s**, while p. 38 prose gives **0.785 s**. Record both if comparing that setting.

For a FloodOpt comparison, publish the sampled cell positions and comparison mask, then compute depth RMSE and signed relative volume error, 100 × (V_num − V_ref) / V_ref, on the same domain. These are explicit reporting conventions for the new run. Also log the adaptive timestep history and the numerical front position with its wet-depth threshold if comparing front arrival. Treat close agreement with the paper as evidence, with no exact numerical tolerance inferred from its rounded tables.

## Original settings still to confirm

- **Domain and raster:** Bates shows the 5 km plot window and along-flow spacing. The exact computational length, cross-flow width, raster dimensions and cell-centre alignment were not established from the paper.
- **Boundary discretization:** The reference prescribes upstream stage and remains dry beyond the front. Bates does not specify the original downstream and lateral boundary flags, stage sampling or interpolation, or boundary placement relative to the first cell centre.
- **Run controls:** The Test 1 values for α, first step on a dry grid, dry-depth threshold and wet-front handling, numerical gravity constant, and final-step handling are unconfirmed. The reported 7.25 s baseline minimum is a result of adaptation.
- **Metric details:** The paper identifies the comparison quantities but does not establish the exact cell mask, reference sampling or quadrature used for its RMSE and volume error.
- **Source of confirmation:** Seek the archived Test 1 raster, boundary/forcing inputs and parameter file, plus the original solver revision or run notes. The 2012 and 2013 papers confirm the analytical construction and document different numerical runs. Their grid and solver settings cannot establish the 2010 configuration.

A FloodOpt run can implement the analytical stage and profile now. Set and report any new numerical choices explicitly, use a domain that keeps the front clear of the downstream boundary through 3,600 s, and describe the result as an independent implementation of the benchmark until the historical settings are confirmed. The current closed, fully wet solver needs a stage boundary, dry-bed wetting and adaptive timestepping before it can run the case.

## Sources

- [Bates, Horritt & Fewtrell (2010)](https://doi.org/10.1016/j.jhydrol.2010.03.027), *Journal of Hydrology* 387, 33–45. Test 1 spans pp. 36–39. Local copy in Papers/.
- [Hunter et al. (2005)](https://doi.org/10.1016/j.advwatres.2005.03.007), *Advances in Water Resources* 28, 975–991. §3.1, p. 980, Eqs. (3.1)–(3.5).
- [de Almeida et al. (2012)](https://doi.org/10.1029/2011WR011570), *Water Resources Research* 48, W05528. §4.1, Eqs. (45)–(51). Local copy in Papers/.
- [de Almeida & Bates (2013)](https://doi.org/10.1002/wrcr.20366), *Water Resources Research* 49, 4833–4849. §5.3, pp. 4841–4842, Eqs. (23)–(26). Local copy in Papers/.
