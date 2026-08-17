import argparse
import numpy as np
import signac

from core import LatticeSimulation, autocorr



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
    parser.add_argument('--action', required=True)
    parser.add_argument('directories', nargs='+')

    args = parser.parse_args()

    project = signac.get_project("/home/tashfiq/wr_lattice/data/workspace")

    M = args.num2
    z = args.num1
    lat = args.str1
    L = 30

    z_str = f"{z:.3f}".replace(".", "-")

    seed = M * 1000000 + int(round(z * 1000))
    print("Seed:", seed)

    rng = np.random.Generator(np.random.Philox(seed))

    WR = LatticeSimulation(z, L, M, lat, p=0.75, rng=rng)
    trajectory, elapsed = WR.run(steps=1500000, equilibration=500000, sim_type="old")

    var_demixed = np.var(trajectory["demixed"].values)
    var_crystal = np.var(trajectory["crystal"].values)
    density = np.mean(trajectory["density"].values)
    autocorr_de = autocorr(trajectory["demixed"].values)
    autocorr_cr = autocorr(trajectory["crystal"].values)

    WR_low = LatticeSimulation(z, L, M, lat, p=0.75, rng=rng, init_type="low")
    trajectory_low, elapsed_low = WR_low.run(steps=1000000, equilibration=500000, sim_type="new")

    WR_high = LatticeSimulation(z, L, M, lat, p=0.75, rng=rng, init_type="high")
    trajectory_high, elapsed_high = WR_high.run(steps=1000000, equilibration=500000, sim_type="new")

    density_low = np.mean(trajectory_low["density"].values)
    density_high = np.mean(trajectory_high["density"].values)

    filename = f"/home/tashfiq/wr_lattice/data/sampling/sweeping/M{M}_z{z_str}_lat-{lat}.npy"
    np.save(filename, np.array([var_demixed, var_crystal, density, elapsed, autocorr_cr, autocorr_de, density_low, density_high]))