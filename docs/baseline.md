# Phase 1: original scientific baseline

Original commit: `b9f7cbe090897f30251fc202223affe4cd56b75c` (main).
Original tree: `2aec6ae9077fce8b453e7450d5cd794dca7c987b`.
The recursive tree contains 323 tracked blobs and 349 entries. See baseline-tree.json for original Git object IDs and paths; these are Git blob hashes, not raw SHA-256 checksums.

No existing file is changed in Phase 1. Anvil is the initial runtime reference (Python 3.12.14, Row 1.0.1); Great Lakes uses Python 3.12.13 and Row 1.0.1. Keep existing environments intact. Record actual package versions privately at test time.

## Capture reference results

Use a separate checkout of the Phase 1 branch, with no production data symlink. Activate the existing wr_lattice environment. Do not run init scripts or Row. If pytest is missing, use a disposable environment copy rather than modifying the production environment.

From the Phase 1 checkout root:
```bash
export PYTHONHASHSEED=0 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1
python -m pytest -p no:cacheprovider tests
python tests/baseline_probe.py > ../wr-baseline-a.json
python tests/baseline_probe.py > ../wr-baseline-b.json
cmp ../wr-baseline-a.json ../wr-baseline-b.json
```
Use fresh output filenames if these already exist. Keep snapshots outside the repository and away from production data. The probe runs original source, not a replacement implementation. It records adjacency order, coloring, update order, initial/final states, trajectories and observables; elapsed time is deliberately excluded. It covers old/new updates on square and triangular lattices and graph construction for all eleven geometries. Python random and legacy NumPy seeds are controlled in the harness in addition to Philox. This does not establish that production coloring is deterministic. If repeatability fails, retain both snapshots and diagnose before accepting a trajectory baseline. No scientific tolerances or golden outputs have been invented.

Later adapt imports only and repeat the probe in the same environment after source moves. Compare graph/state arrays exactly and investigate any numerical differences before accepting them. Cross-environment comparisons are a separate validation. The test suite is prepared, not yet executed on either cluster.

Known issues outside scope: density seed collisions, sweep variance interpretation, notebook errors, unfinished correlation code and C++ RNG behavior. Preserve scientific methodology.
