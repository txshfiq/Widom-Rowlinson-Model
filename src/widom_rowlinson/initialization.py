"""Experiment initialization with explicit confirmation for fresh runs."""
import argparse
from pathlib import Path

import numpy as np

from widom_rowlinson import paths


def simulation_statepoints():
    for L in [18, 27, 36, 45, 54]:
        for z in np.round(np.linspace(0.2, 0.7, 30), 3):
            for M in [40]:
                for r in range(1, 21):
                    yield {"z": float(z), "M": M, "L": L, "lat": "triangular", "run": r, "param": "crystal"}


def density_statepoints():
    for L in [21, 24, 27, 30, 33, 36, 39, 42]:
        for M in [30, 40]:
            for run in range(50):
                yield {"M": M, "L": L, "lat": "triangular", "run": run + 1}


def sweep_statepoints():
    for M in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]:
        for z in np.linspace(0.01, 14, 240):
            yield {"z": z, "M": M, "lat": "bathroom", "L": 24}

def low_z_statepoints():
    for M in [10, 20, 30, 40]:
        for z in np.geomspace(1e-5, 0.5, 200):
            yield {"z": float(z), "M": M, "lat": "hexagonal"}


def initialize(statepoints, data_root, *, dry_run=False):
    """Return requested job count; only initialize missing jobs."""
    root = Path(data_root)
    if not root.is_dir():
        raise FileNotFoundError(f"Data directory missing or inaccessible: {root}")
    points = list(statepoints)
    if dry_run:
        return len(points)

    import signac

    project = signac.init_project(str(root))
    for sp in points:
        job = project.open_job(sp)
        if not job.isfile("signac_statepoint.json"):
            job.init()
    return len(points)


def main(factory, argv=None):
    from widom_rowlinson.reset import fresh_initialize
    parser = argparse.ArgumentParser(description="Archive all workspace jobs and initialize a fresh experiment, or append.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Count requested statepoints without writing.")
    mode.add_argument("--preview", action="store_true", help="Print proposed statepoints without writing.")
    mode.add_argument("--append", action="store_true", help="Keep existing jobs and outputs.")
    parser.add_argument("--yes", action="store_true", help="Confirm fresh initialization without prompting.")
    parser.add_argument("--data-root", type=Path, help="Existing isolated directory; fresh reset is repository-only.")
    parser.add_argument("--force-unlock", action="store_true",
                        help="Archive stale output locks during fresh initialization only.")
    args = parser.parse_args(argv)
    if args.force_unlock and (args.append or args.preview or args.dry_run):
        parser.error("--force-unlock requires fresh initialization")
    root = args.data_root if args.data_root is not None else paths.require_data()
    if not root.is_dir():
        parser.error("Data directory missing or inaccessible")
    points = list(factory())
    if args.preview:
        import pandas as pd
        print(pd.DataFrame(points).to_string(index=False))
    if args.dry_run or args.preview:
        print(f"Requested {len(points)} statepoints; no changes made.")
        return
    if args.append:
        count = initialize(points, root)
    else:
        if args.data_root is not None:
            parser.error("Fresh reset requires the repository data root; use --append for isolated roots.")
        if Path.cwd().resolve() != paths.ROOT:
            parser.error("Wrong imported repository; check PYTHONPATH and current directory.")
        action = {simulation_statepoints: "run_simulation", sweep_statepoints: "sweep",
                  density_statepoints: "densities", low_z_statepoints: "low_z_densities"}[factory]
        count = fresh_initialize(action, points, root, paths.ROOT, yes=args.yes,
                                 force_unlock=args.force_unlock)
    print(f"Initialized or retained {count} jobs in {root}")
