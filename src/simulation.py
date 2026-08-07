import argparse
import numpy as np
import signac

from core import LatticeSimulation, binder_cumulant, susceptibility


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
        required=False,
        help="Order Parameter to measure (crystal, demixed)"
    )
    parser.add_argument('--action', required=True)
    parser.add_argument('directories', nargs='+')

    args = parser.parse_args()

    project = signac.get_project("/home/tashfiq/wr_lattice/data/workspace")

    L = args.num3
    M = args.num2
    z = args.num1
    lat = args.str1
    run = args.num4
    param = args.str2

    rng = np.random.Generator(np.random.Philox(run))

    WR = LatticeSimulation(z, L, M, lat, p=0.8, rng=rng, param=param)
    trajectory, elapsed = WR.run(steps=1500000, equilibration=500000)
    z_str = f"{z:.3f}".replace('.', '-')

    if param is None:
        filename = f"data/sampling/all_L{L}_M{M}_z{z_str}_{lat}_run{run}.csv"
        trajectory.to_csv(filename, index=False)
    else:
        filename = f"data/sampling/detailed/{param}_L{L}_M{M}_z{z_str}_{lat}_run{run}.npy"
        U_L = binder_cumulant(trajectory[param].to_numpy())
        s = susceptibility(trajectory[param].to_numpy(), M, L, param)
        rho = np.mean(trajectory["density"].to_numpy())
        np.save(filename, np.array([U_L, s, rho, elapsed]))

    