"""Additive experiment initialization; no deletion or simulation execution."""
import argparse
from pathlib import Path

import numpy as np

from widom_rowlinson import paths


def simulation_statepoints():
    for L in [18, 27, 36, 45, 54]:
        for z in np.round(np.linspace(0.5, 1.5, 30), 3):
            for M in [30]:
                for r in range(1, 11):
                    yield {"z": float(z), "M": M, "L": L, "lat": "triangular", "run": r, "param": "crystal"}


def density_statepoints():
    for L, lat in zip([33], ["triangular"]):
        for M in [6, 10, 15, 20, 30]:
            for run in range(20):
                yield {"M": M, "L": L, "lat": lat, "run": run + 1}


def sweep_statepoints():
    for M in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]:
        for z in np.linspace(0.01, 14, 240):
            yield {"z": z, "M": M, "lat": "bathroom", "L": 24}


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
    parser = argparse.ArgumentParser(description="Add experiment jobs without deleting existing data.")
    parser.add_argument("--dry-run", action="store_true", help="Count requested statepoints without writing anything.")
    parser.add_argument("--data-root", type=Path, help="Existing data directory; defaults to repository data/.")
    args = parser.parse_args(argv)
    root = args.data_root if args.data_root is not None else paths.require_data()
    count = initialize(factory(), root, dry_run=args.dry_run)
    print(f"{'Dry run: requested' if args.dry_run else 'Initialized or retained'} {count} jobs in {root}")
    print("Existing jobs and outputs are retained. Use a dedicated workspace or filter Row actions by experiment schema.")
