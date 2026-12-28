import argparse
from widom_rowlinson.paths import DATA, require_data
from pathlib import Path

import numpy as np

from widom_rowlinson.core import LatticeSimulation


def create_density_output_path(lat: str, M: int, z_str: str) -> Path:
    require_data()
    output_dir = (
        DATA
        / "LowFugacity"
        / lat
        / f"M{M}"
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir / f"z_{z_str}.txt"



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
    require_data()

    M = args.num2
    z = args.num1
    lat = args.str1




    seed = int(round(z * M * 1_000_000))
    rng = np.random.Generator(np.random.Philox(seed))

  
    WR = LatticeSimulation(z, L=50, M=M, lat=lat, p=0.8, rng=rng)
    trajectory, elapsed = WR.run(steps=1000000, equilibration=250000, sim_type="old")
    rho = np.mean(trajectory["density"])
    
    z_str = f"{z:.7f}".replace('.', '-')
    
    filename = create_density_output_path(lat, M, z_str)
   
    with open(filename, "w") as file:
        file.write(str(rho))

