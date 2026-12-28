import argparse
from pathlib import Path
from widom_rowlinson.paths import FREE_ENERGY, require_data

import numpy as np

from widom_rowlinson.core import LatticeSimulation


def create_density_output_path(lat: str, M: int, run: int, L: int) -> Path:
    require_data()
    output_dir = (
        FREE_ENERGY
        / lat
        / f"M{M}"
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir / f"run_{run}L_{L}.npz"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--num2", "-M",
        type=int,
        required=True,
        help="Number of species in system"
    )
    parser.add_argument(
        "--num3", "-L",
        type=int,
        required=True,
        help="Size of lattice (L x L)"
    )
    parser.add_argument(
        "--num4", "-run",
        type=int,
        required=True,
        help="Run number"
    )
    parser.add_argument(
        "--str1", "-lat",
        type=str,
        required=True,
        help="Type of Lattice"
    )

    parser.add_argument('--action', required=True)
    parser.add_argument('directories', nargs='+')

    args = parser.parse_args()
    require_data()

    L = args.num3
    M = args.num2
    lat = args.str1
    run = args.num4


    seed = M + run
    print("Seed:", seed)

    rng = np.random.Generator(np.random.Philox(seed))

    WR = LatticeSimulation(0, L, M, lat, p=0.75, rng=rng)
    d, _ ,_ = WR.run_increment(
                                                                equilibration=200000,
                                                                steps=100000,
                                                                z_step=0.5,
                                                                z_max=25,
                                                            )

    filename = create_density_output_path(lat, M, run, L)
    
    
    y1 = []
    y2 = []

    for value in d.values():
        if isinstance(value, tuple):
            y1.append(value[0])
            y2.append(value[1])
        else:
            y1.append(value)
            y2.append(value)


    np.savez(
        filename,
        keys=np.array(list(d.keys())),
        low=np.array(y1),
        high=np.array(y2),
    )