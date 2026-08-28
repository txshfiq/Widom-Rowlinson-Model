import argparse
import numpy as np
import matplotlib.pyplot as plt

from core import LatticeSimulation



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
        help="Number of unit cells"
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


    M = args.num2
    lat = args.str1
    L = args.num3


    low_seed = M
    print("Low Seed:", low_seed)

    WR = LatticeSimulation(0, L, M, lat, p=0.75, rng=np.random.Generator(np.random.Philox(low_seed)))
    d, _ ,_ = WR.run_increment(
                                                                equilibration=30000,
                                                                steps=10000,
                                                                z_step=0.3,
                                                            
                                                            )

    filename = f"src/tests/density/{lat}/M{M}.npz"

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