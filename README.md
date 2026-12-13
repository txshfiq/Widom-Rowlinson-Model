# Widom–Rowlinson lattice model

Research code for Monte Carlo simulations of the lattice Widom–Rowlinson model, including lattice geometry, order-parameter measurements, finite-size scaling, fugacity sweeps and density analysis.

## Repository layout

| Path | Purpose |
| --- | --- |
| src/widom_rowlinson/ | Active scientific package, lattice generation, visualization, paths, initialization and HPC dispatch |
| simulations/ | Simulation, sweep and density command-line entry points |
| experiments/ | Fresh or additive Signac experiment initializers |
| analysis/ | Active finite-size scaling, fugacity and density notebooks |
| notebooks/ | Interactive laboratory notebook |
| datasets/historical_density/ | Historical density notebook, NPZ datasets and figures |
| legacy/ | Archived C++ and Python implementations, notebooks, headers, adjacency lists and binaries |
| hpc/ | Anvil and Great Lakes usage guides |
| tests/ | Scientific regression, path, initialization and HPC tests |
| docs/ | Preservation manifest, baseline and migration records |
| data/ | External research storage; never commit it |

## Installation

Keep the validated cluster environment intact. The portable environment.yml is a dependency specification, not a lockfile. For a new isolated environment, review it and use conda env create -f environment.yml (choose a distinct name with -n if wr_lattice already exists). Activate the selected environment, then install the package from the repository root:

```bash
python -m pip install -e . --no-deps --no-build-isolation
```

Alternatively export PYTHONPATH="$PWD/src". Row 1.0.1 is a separate executable dependency; use the cluster's existing validated installation or install it separately. See the HPC guides before submitting.

## Data and experiment initialization

The data/ root may be a directory or a symlink to existing storage. Do not replace it. Before production migration, follow [the preservation gate](docs/data-preservation.md), including verified persistent backups and scheduler checks.

From the repository root, with an existing data directory:

```bash
python experiments/init.py --dry-run
python experiments/init_density.py --dry-run
python experiments/init_sweep.py --dry-run
```

Default initialization now archives the selected experiment's old workspace jobs, recognized outputs and logs, and local Row cache before creating fresh jobs. Use --append to retain existing data, --preview for a parameter table, and --yes to confirm without a prompt. Fresh initialization requires an idle Slurm queue and the repository data root. See [v1.0.1 usage and limitations](docs/release-v1.0.1.md). --data-root is supported for read-only previews and additive initialization only. Do not initialize concurrently with other writers.

## HPC workflow

See [Anvil](hpc/anvil/README.md) and [Great Lakes](hpc/greatlakes/README.md). Use the schema-aware wrapper rather than unfiltered Row submission:

```bash
python -m widom_rowlinson.hpc select run_simulation
python -m widom_rowlinson.hpc submit run_simulation --cluster anvil --account "$WR_ACCOUNT"
```

The second command is a dry run for all eligible matching jobs. Use --limit 1 to preview a single job, or --limit N to cap submissions. Review the generated script before adding --execute. Refresh PYTHONPATH after changing checkout and verify the imported repository root matches your current directory. Great Lakes live submission passed; Anvil live execution remains unconfirmed. Follow the preservation gate before production use. Actions are run_simulation, sweep and densities, with original walltimes of 6, 6 and 7 hours. The guarded wrapper refuses existing output files and writes per-action completion records after validating output structure. Direct simulation CLI calls bypass these guards. Existing sampling, sampling/sweeping and results directories must be prepared in the intended data root before running relevant actions.

## Scientific validation

In an isolated checkout with the existing reference environment:

```bash
export PYTHONHASHSEED=0 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/src"
python -m pytest -p no:cacheprovider tests
python tests/baseline_probe.py > ../wr-validation-baseline.json
cmp tests/fixtures/anvil_baseline.json ../wr-validation-baseline.json
```

Use a fresh output filename if needed. The exact baseline covers selected lattice construction, trajectories and observables; it does not certify every production run. Known scientific issues (including density seed collisions and sweep variance interpretation) are documented in [the baseline notes](docs/baseline.md) and intentionally unchanged.

## Historical materials and local state

Historical notebooks retain saved outputs; execute only disposable copies. Legacy scripts may contain destructive operations and obsolete absolute paths. Compatibility imports and C++ path symlinks remain for archival use; they are not active workflow entry points. See [legacy notes](legacy/README.md).

The tracked .row scheduler state and editor settings remain temporarily pending verified local backups. Do not use git clean -fdx or destructive resets. Python bytecode is regenerated and is not scientific data. The shared workflow.toml is tracked; keep private allocation settings outside Git.

## Release notes

See [v1.0.0 release notes](docs/release-v1.0.0.md) for validation scope, migration and known limitations.

## Migration records

See [Phase 2](docs/phase-2-paths.md), [Phase 3](docs/phase-3-layout.md), [Phase 4](docs/phase-4-preservation.md), [Phase 5](docs/phase-5-initialization.md), [Phase 6](docs/phase-6-hpc.md) and [Phase 7](docs/phase-7-hygiene.md). See [Phase 8 validation](docs/phase-8-validation.md) for strict Anvil and portable Great Lakes tests, Micromamba support and remaining deployment gates.
