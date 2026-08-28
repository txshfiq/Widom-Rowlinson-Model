from core import LatticeSimulation
import numpy as np
import pandas as pd

error_count = 0

for i in range(2, 40, 2):

    try:
        thingy = LatticeSimulation(
            z=1, L=i, M=2, lat="hexagonal", p=0.75,
            rng=np.random.Generator(np.random.Philox(1))
        )

        print(f"L={i} worked, k={thingy.k}")

    except ValueError as error:
        error_count += 1
        print(f"L={i} didn't work: {error}")

print(f"Total errors: {error_count}")