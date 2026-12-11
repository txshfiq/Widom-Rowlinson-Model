import argparse
from widom_rowlinson.paths import SWEEPING, require_data
import numpy as np

from widom_rowlinson.core import LatticeSimulation, autocorr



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
        "--str1", "-lat",
        type=str,
        required=True,
        help="Type of Lattice"
    )
    parser.add_argument(
        "--num3", "-L",
        type=int,
        required=True,
        help="Size of Lattice"
    )

    parser.add_argument('--action', required=True)
    parser.add_argument('directories', nargs='+')


    args = parser.parse_args()
    require_data()

    M = args.num2
    z = args.num1
    lat = args.str1
    L = args.num3

    z_str = f"{z:.3f}".replace(".", "-")

    seed = M * 1000000 + int(round(z * 1000))
    print("Seed:", seed)

    rng = np.random.Generator(np.random.Philox(seed))

    WR = LatticeSimulation(z, L, M, lat, p=0.75, rng=rng, param="crystal")
    trajectory, elapsed = WR.run(steps=1500000, equilibration=500000, sim_type="old")
    # trajectory, elapsed = WR.run(steps=100, equilibration=5, sim_type="old")

    var_crystal = np.var(trajectory["crystal"].values)
    # autocorr_de = autocorr(trajectory["demixed"].values)
    autocorr_cr = autocorr(trajectory["crystal"].values)
    mean_crystal = np.mean(trajectory["crystal"].values)


    filename = SWEEPING / f"M{M}_z{z_str}_lat-{lat}.npy"
    np.save(filename, np.array([var_crystal, autocorr_cr, mean_crystal, elapsed]))