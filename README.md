# Multicomponent Widom–Rowlinson model on Archimedean Lattices

Research code for Monte Carlo simulations of the multicomponent Widom–Rowlinson model, including lattice geometry compatibility and various analysis codes. 

## Repository layout

| Path | Purpose |
| --- | --- |
| src/widom_rowlinson/ | Active scientific package, lattice generation, visualization, paths, initialization and HPC dispatch |
| simulations/ | Simulation, sweep and density command-line entry points |
| experiments/ | Fresh or additive Signac experiment initializers |
| analysis/ | Various analysis notebooks |
| notebooks/ | Interactive laboratory notebook |
| datasets/historical_density/ | Historical density notebook, NPZ datasets and figures |
| legacy/ | Archived C++ and Python implementations, notebooks, headers, adjacency lists and binaries |
| tests/ | Scientific regression, path, initialization and HPC tests |
| data/ | External research storage |

## Installation

For a new isolated environment, review environment.yml and use conda (or micromamba) env create -f environment.yml (choose a distinct name with -n if wr_lattice already exists). Activate the selected environment, then install the package from the repository root:

```bash
python -m pip install -e . --no-deps --no-build-isolation
```

Alternatively export PYTHONPATH="$PWD/src".

## Data and experiment initialization

From the repository root, with an existing data directory:

```bash
python experiments/init.py --dry-run
python experiments/init_density.py --dry-run
python experiments/init_sweep.py --dry-run
```

Default initialization archives all Signac workspace jobs across all methods and the local Row cache, then creates only the requested jobs. It archives recognized outputs and logs only for the selected method; low-z density outputs and logs are always preserved. Use --append to keep existing jobs and outputs, --preview for a parameter table, and --yes to confirm without a prompt.

Fresh density initialization archives only the lattice folders named in the new grid under
`data/freeEnergy/`. Other lattices stay in place. Rerunning a lattice replaces its whole folder.

If a timeout leaves a `.wr-lock`, verify that the writer has stopped, then add
`--force-unlock` to the usual fresh initialization command, for example
`python experiments/init_density.py --force-unlock`. This archives locks in the reset
scope along with the normal reset under `data/.wr-archive/`. It does not bypass
the Slurm check or confirmation prompt.

## Running jobs

```bash
python -m widom_rowlinson.hpc select run_simulation
python -m widom_rowlinson.hpc submit run_simulation --cluster anvil --account "$WR_ACCOUNT"
```

The second command is a dry run for all eligible matching jobs. Use --limit 1 to preview a single job; not specifying a limit value will automatically set the limit to the total number of available statepoints. Review the generated script before adding --execute.
