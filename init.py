# init.py for wr_lattice
import numpy as np
import signac
import os
import shutil
import glob

project = signac.init_project("/home/x-tbashar/wr_lattice/data")

directory = "/home/x-tbashar/wr_lattice/data/workspace"

for item in os.listdir(directory):
    item_path = os.path.join(directory, item)
    if os.path.isdir(item_path):
        shutil.rmtree(item_path)


arr = [15, 30, 45, 60, 75]

z_vals = np.round(np.linspace(1.7-0.2, 1.7+0.2, 10), 3)

M_vals = [5]
R = 20


for L in arr:
    for z in z_vals:
        for M in M_vals:
            for r in range(1, R+1): 
                sp = {"z": float(z), "M": M, "L": L, "lat": "triangular", "run": r, "param": "demixed"}
                job = project.open_job(sp).init()
                print(job)


files = glob.glob(os.path.join("/home/x-tbashar/wr_lattice/data/sampling/", "*"))
for f in files:
    if os.path.isfile(f): 
        os.remove(f)

files = glob.glob(os.path.join("/home/x-tbashar/wr_lattice/data/results/", "*"))
for f in files:
    if os.path.isfile(f): 
        os.remove(f)

print(arr)