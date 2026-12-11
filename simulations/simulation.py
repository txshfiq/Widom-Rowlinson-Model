import argparse
from widom_rowlinson.paths import SAMPLING, require_data
from pathlib import Path

import numpy as np

from widom_rowlinson.core import LatticeSimulation, binder_cumulant, susceptibility


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--num1", "-z",
        type=float,
        required=True,
        help="Fugacity of system"
    )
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
    parser.add_argument(
        "--str2", "-param",
        type=str,
        required=True,
        help="Type of parameter to measure"
    )

    parser.add_argument('--action', required=True)
    parser.add_argument('directories', nargs='+')

    args = parser.parse_args()
    require_data()

    L = args.num3
    M = args.num2
    z = args.num1
    lat = args.str1
    param = args.str2
    run = args.num4



    rng = np.random.Generator(np.random.Philox(run))

  
    WR = LatticeSimulation(z, L, M, lat, p=0.8, rng=rng, param=param)
    trajectory, elapsed = WR.run(steps=10000000, equilibration=2500000, sim_type="old")
    z_str = f"{z:.3f}".replace('.', '-')
    
    filename = SAMPLING / f"{param}_L{L}_M{M}_z{z_str}_{lat}_run{run}.npy"
    U_L = binder_cumulant(trajectory[param].to_numpy())
    s = susceptibility(trajectory[param].to_numpy(), M, L, param)
    np.save(filename, np.array([U_L, s, elapsed]))
