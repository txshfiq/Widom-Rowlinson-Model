from core_temp import LatticeSimulation
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


WR = LatticeSimulation(z=0.1, M=20, L=30, lat="triangular", p=0.75)
trajectory, elapsed = WR.run(steps=20, equilibration=10, sim_type="old", save_states=False)
WR.corr_func(10)