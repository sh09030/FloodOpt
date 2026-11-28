# FloodOpt

Final year project investigating differentiable flood hydraulics and constrained drainage-capacity allocation.

The implemented foundation is a CPU float64, two-dimensional local-inertial surface-flow solver. Drainage optimization and evaluation across held-out storms are the next research stage; they are not presented as completed capabilities.

## Get started

```bash
git clone https://github.com/sh09030/FloodOpt.git
cd FloodOpt
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -B -m unittest discover -v
python -B hydraulic_solver.py --demo
```

The pinned dependencies match the development environment. The recorded hydraulic core release passed **54 automated tests** on 28 November 2026. See the saved test log and environment record for the measured release evidence.

To run a custom scenario, start with the saved demo configuration:

```bash
python -B hydraulic_solver.py \
  --scenario benchmarks/solver_release/demo/scenario.json \
  --output benchmarks/solver_release/my_case
```

The entry point exports depth/discharge fields, a water ledger, timestep schedule, diagnostic plot and summary. See [the solver usage guide](benchmarks/solver_release/READ_ME.txt) for units and boundary conventions.

## Main files

| File | Purpose |
| --- | --- |
| `hydraulic_solver.py` | JSON scenario and demonstration entry point |
| `differentiable_hydraulics.py` | Differentiable surface engine and boundary conditions |
| `reference_swe.py` | Independent flat-bed, inviscid full-SWE benchmark comparator |
| `run_solver_release.py` | Hydraulic core release acceptance experiments |
| `test_solver_release.py` | Boundary, timestep, reference and scenario regression tests |
| `test_differentiable_hydraulics.py` | Water-budget and derivative checks |
| `hydraulic_1d.py`, `hydraulic_2d.py` | Earlier benchmark implementations |
| `paper_benchmarks.py`, `convergence_study.py` | Idealized paper comparisons and refinement studies |
| `two_cell_solver.py`, `two_cell_verification.py` | Initial two-cell work retained for reference |
| `literature_review/` | Review protocol, assessment code and curated evidence outputs |

The preceding differentiable prototype is preserved in `benchmarks/solver_release/baseline/`.

## Verification and results

```bash
# Core acceptance suite, including nonlinear 2D comparisons
python -B run_solver_release.py

# Earlier gradient, standing-wave and refinement investigation
python -B run_remaining_verification.py

# Earlier implemented paper and grid benchmark suite
python -B run_hydraulic_verification.py
```

These commands regenerate outputs in `benchmarks/`. The repository includes compact profiles, metrics, plots, test logs, scientific reports and the release demo ledger. Large per-timestep CSV logs and ZIP bundles remain local and are ignored by Git.

Start with:

- [Hydraulic core release report](benchmarks/solver_release/HYDRAULIC_CORE_RELEASE.pdf)
- [Supported solver scope](benchmarks/solver_release/SUPPORTED_SCOPE.json)
- [Measured release results](benchmarks/solver_release/results.json)
- [Release test log](benchmarks/solver_release/automated_tests.txt)
- [Historical benchmark assessment](benchmarks/HYDRAULIC_IMPLEMENTATION_REPORT.md)
- [Literature review](literature_review/output/FloodOpt_Literature_Review.pdf)
- [Closest-work and research-gap assessment](literature_review/gap_assessment/output/FloodOpt_Closest_Work_Comparison.pdf)

## Scope and interpretation

The surface engine supports terrain, wetting/drying, spatial roughness, blocked cells, rainfall, local water-limited drainage, four-edge boundary conditions and vector friction. Adaptive forward trajectories can be replayed on frozen timestep schedules for parameter differentiation. This does **not** differentiate adaptive timestep selection itself.

The mild nonlinear 2D mound benchmark had about 2.44 mm domain depth RMSE against the independent numerical full-SWE comparator at the finest tested grid. The dry dam-break stress case showed much larger errors at high Froude numbers. Passing mass balance and CFL checks does not establish hydraulic accuracy for every flow regime.

Full sewer-network hydraulics, field calibration, universal high-Froude accuracy and complete historical urban-paper replication are not claimed. The original Glasgow and North Greenwich processed datasets are still missing, and the historical 2012 oscillation discrepancy remains open. The literature review and research-gap claim also remain bounded by their documented assessment and access limits.

## Local reference material

Third-party PDFs in `Papers/`, downloaded full texts, raw search caches, virtual environments, document-rendering intermediates and local backup archives are retained on the development machine but excluded from this repository. See the source/configuration records and bibliography for paper identifiers. Rebuilding the literature documents may require those locally retained inputs and additional document-generation dependencies; the commands above reproduce the hydraulic code and numerical experiments.

## Everyday Git workflow

```bash
git pull --ff-only
# Edit code, run the relevant checks, then inspect the changes.
git status
git diff
git add <files-you-want-to-save>
git commit -m "Describe the change"
git push
```

Keep large generated logs and machine-specific files out of commits. Commit code, configuration, concise evidence and explanations of what changed.
