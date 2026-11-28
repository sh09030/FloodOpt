FloodOpt remaining hydraulic work — first batch
Run from /Users/mac/Desktop/FYP/FloodOpt:
  .venv/bin/python -B run_remaining_verification.py
Tests only:
  .venv/bin/python -B -m unittest discover -v

New implementation: differentiable_hydraulics.py
New tests: test_differentiable_hydraulics.py
All new experiment outputs: benchmarks/remaining_work/

Read FloodOpt_Hydraulic_Verification_Progress.pdf first.
Raw measured results: results.json, six CSV tables, two fine-reference NPZ profiles.
The mean squared-depth event objective has units m2. Capacities and rainfall are m/s; q is m2/s; volumes are m3.
Fixed timesteps are held constant in gradient perturbation checks. Hard switches are not smoothed; classical derivatives at ties may not exist.
The analytical 2D wave is a small-amplitude inviscid limit, not urban field validation.
Truncation comparison measures gradient-vector differences, not design performance.
See IMPLEMENTATION_LEDGER.txt for review fixes and remaining work.
