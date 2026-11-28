# Source and configuration record

Local read-only references are in Papers/. Published page numbers and equation numbers below refer to those PDFs.

## Bates, Horritt & Fewtrell (2010)

DOI https://doi.org/10.1016/j.jhydrol.2010.03.027

- pp. 34–36, Eqs. (3), (11), (14): shared continuity, semi-implicit discharge and CFL-based step selection. General alpha range 0.2–0.7. FloodOpt selects 0.7.
- pp. 36–39, Test 1, Figs. 1–4, Tables 1–3: u=1 m/s, n=0.03, dx=50 m, T=3600 s. Spacings 5/10/25/50/100/200 m and n=0.01/0.03/0.06/0.09.
- Eq. (15) prints an outer 7/3 exponent; use 3/7 from Hunter (2005), Eq. (3.5), and the later 2012/2013 derivations. Use n²u²(ut−x) in the general profile.
- pp. 39–40, Test 2, Figs. 5–6, Table 4: u=1 m/s, adverse bed slope 0.001, n=0.03, dx=50 m, T=3600 s. Runge–Kutta reference and the same spacing/friction sweeps.
- pp. 40–41, Test 3, Figs. 7–8: stage 4 sin(2πt/14400), slope 0.001, T=7200 s, dx=50 m. Roughness 0.01/0.03/0.06/0.09. No analytical transient reference.
- pp. 41–43, Test 4: Greenfields, Glasgow. Original manually processed terrain/building grid and inflow are required.

The diffusive code in this implementation is a regularized Manning storage-cell comparison. Its small-gradient linearized flux and matching timestep regularization is a FloodOpt choice, and its fine-grid/friction sweeps have not been reproduced in full.

## de Almeida, Bates, Freer & Souvignet (2012)

DOI https://doi.org/10.1029/2011WR011570

- §3.1, Eq. (15) and paragraph 19: alpha=0.7 default.
- §3.2, Eqs. (34)–(36): q-upwind combines current face q with the neighbour selected by its sign.
- §3.3, Eqs. (39)–(40): q-centered combines current face q with the arithmetic mean of the two neighbours. Theta=1 restores Bates.
- §4.1, Eqs. (44)–(51), Fig. 2: 32×240 square cells at 25 m spacing. Horizontal bed. n=0.01,u=0.4 and n=0.005,u=0.635. Snapshot times 2700,5400,9000 s. Upwind/centered theta=0.9 and 0.8.
- §4.2, Fig. 3: same grid, slope 0.001, u=0.4, n=0.03 and 0.01, snapshots 1080,2160,2880,3600 s.
- §4.3, Figs. 4–5: North Greenwich, London. 4.6×2.5 km at 2 m resolution, processed March 1999 terrain with MasterMap buildings raised 15 m. Multiple HR Wallingford discharge hydrographs, 200-year event and two defence failures. n=0.035 and 0.025; centered theta=0.9.
- The independent full-dynamic Roe solver plotted in this paper is not part of this implementation.

The 20 idealized scheme comparisons use uniform 1D strips. Two additional horizontal cases execute the published 32×240 grid in the 2D core. Its sqrt(2) timestep safety reduction is a FloodOpt choice.

## de Almeida & Bates (2013)

DOI https://doi.org/10.1002/wrcr.20366

- §5.1, Eqs. (17)–(19), pp. 4837–4839: q=2 m²/s, n=0.03, Gaussian depth profile (4/g)^(1/3)[1+0.5 exp(−16(x/L−0.5)²)]. Bed follows dz/dx=−(1−q²/(gh³))h'−n²q²/h^(10/3).
- Test 1 lengths 1000,500,250,125,62.5 m. dx=1 m except 62.5 m uses dx=0.5 m. Additional +0.36 m depth offset. Initial h is the full-dynamic reference and initial q=2. Left discharge q=2; right depth equals the reference boundary depth. All 19 steady runs stop after measured depth and discharge change rates stay below 1e-7 for 100 s.
- §5.2, Eqs. (20)–(22), pp. 4839–4841: h=9/8+0.25 sin(πx/500) on a 5 km reach, shortened to 1000 and 250 m with wavelength compressed proportionally. Offsets −0.16,0,+0.47 m. q=2, n=0.03, theta=1. dx=1 m is a FloodOpt selection applied consistently across this sweep.
- §5.3, Eqs. (23)–(26), Fig. 9, pp. 4841–4842: n=0.005,0.01,0.02,0.03, approximate u=0.95,0.60,0.38,0.29 m/s with constant n²u³; dx=1 m, T=3600 s. Centered theta=0.8,0.9,1,1 respectively.
- Exact velocities are unreported beyond approximate values. FloodOpt anchors u=0.95 at n=0.005 and computes the others from constant n²u³. This is explicitly a reconstructed input.
- §5.4, Fig. 10, p. 4842: same n/u, centered theta=0.9 for n=0.005/0.01 and 1 otherwise. The adverse slope 0.001 is inferred from Fig. 10's bed rising 4 m over 4000 m. The text does not explicitly give its number.
- Steady published mean/max errors: 1.9/3.5 cm at L=1000 m and 7.5/15.3 cm at L=62.5 m, with zero offset.
- Horizontal published front lag at increasing u: 10,29,134,529 m. Sloping published lag: 12.4,32.7,112,340.8 m. FloodOpt uses a 1 mm reporting threshold; the exact historical front threshold is unconfirmed.
- The paper's 10 cm grid comparison and full-dynamic Roe check are additional reference calculations not fully repeated here.

## Urban input search

Checked the local Papers folder, the original papers, official Bristol download/training pages, Bristol research records and targeted public-data searches. The Bristol distribution archive was inspected without executing its binaries; it contains Buscot river examples, not the processed Glasgow or North Greenwich inputs. Its file list is in bristol_distribution_listing.txt.

- Distribution https://www.bristol.ac.uk/geography/media/lisflood/lisflood-fp.zip
- Training https://www.bristol.ac.uk/geography/research/hydrology/models/lisflood/training/
- Primary 2012 urban description https://doi.org/10.1029/2011WR011570

Required to finish the historical urban comparisons: processed DEM/building grid, original cell coordinates and domain mask, inflow/source hydrographs and locations, all boundary conditions, roughness map or uniform setting, simulation time, and the published comparison depth fields. A substitute modern DEM does not establish the original result.
