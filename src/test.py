import argparse

from core import LatticeSimulation, autocorr
import numpy as np
import pandas as pd
import signac

if __name__ == "__main__":
    
    parser = argparse.ArgumentParser()
        
    parser.add_argument(
        "--num2", "-p",
        type=float,
        required=True,
        help="Probability of cluster flip not ocurring"
    )


    parser.add_argument('--action', required=True)
    parser.add_argument('directories', nargs='+')

    args = parser.parse_args()

    project = signac.get_project("/home/tashfiq/wr_lattice/data/workspace")

    p = args.num2
   
    rng = np.random.Generator(np.random.Philox(round(p * 1000000)))  # Seed based on z for reproducibility

    WR = LatticeSimulation(z=4.5, L=40, M=6, lat="square", p=p, rng=rng)
    trajectory, elapsed = WR.run(steps=1000000, equilibration=200000, sim_type="new") 

    autocorr_d = autocorr(trajectory["demixed"].to_numpy())
    autocorr_c = autocorr(trajectory["crystal"].to_numpy())
    filename = f"/home/tashfiq/wr_lattice/src/temp2/{p:.3f}.npy"
    np.save(filename, np.array([autocorr_d, autocorr_c, elapsed]))