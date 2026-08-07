# init.py for wr_lattice
import numpy as np
import signac
import os
import shutil
import glob

project = signac.init_project("/home/tashfiq/wr_lattice/data")

directory = "/home/tashfiq/wr_lattice/data/workspace"

for item in os.listdir(directory):
    item_path = os.path.join(directory, item)
    if os.path.isdir(item_path):
        shutil.rmtree(item_path)

for M in [2, 3, 4, 5, 6, 7, 8, 9]:
    for z in np.linspace(0.01, 8, 300):
        sp = {"z": z, "M": M, "lat": "triangular"}
        job = project.open_job(sp)
        job.init()
        print(job)


files = glob.glob(os.path.join("/home/tashfiq/wr_lattice/data/sampling/sweeping/", "*"))
for f in files:
    if os.path.isfile(f): 
        os.remove(f)

files = glob.glob(os.path.join("/home/tashfiq/wr_lattice/data/results/", "*"))
for f in files:
    if os.path.isfile(f): 
        os.remove(f)
