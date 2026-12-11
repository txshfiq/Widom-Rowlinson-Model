from core import LatticeSimulation
from matplotlib import pyplot as plt
import numpy as np


def windowed_variance(data, window_size):
    """
    Calculate the variance of the data in a sliding window.

    Parameters:
    - data: 1D array-like, the input data.
    - window_size: int, the size of the sliding window.

    Returns:
    - variances: 1D array, the variance of the data in each window.
    """
    variances = []
    for i in range(len(data) - window_size + 1):
        window = data[i:i + window_size]
        variances.append(np.var(window))
    return np.array(variances)

WR = LatticeSimulation(z=6, M=9, L=30, lat="bathroom", p=0.75, param="crystal")
trajectory, elapsed, states = WR.run(steps=1000000, equilibration=100, sim_type="old", save_states=True)
variances = windowed_variance(trajectory['crystal'], window_size=1000)

plt.plot(trajectory['crystal'], label="Crystal")
plt.plot(variances, label="Windowed Variance", color='orange')
plt.xlabel("Time")
plt.ylabel("Crystal Density")
plt.legend()
plt.savefig("crystal_density.png")

WR.show_state(states[-1])