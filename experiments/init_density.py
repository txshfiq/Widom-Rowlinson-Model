# init.py for wr_lattice
import numpy as np
import signac
import os
import shutil
import glob
from widom_rowlinson.paths import DATA, WORKSPACE, SAMPLING, RESULTS, SWEEPING, require_data

require_data()

project = signac.init_project(str(DATA))

directory = str(WORKSPACE)

for item in os.listdir(directory):
    item_path = os.path.join(directory, item)
    if os.path.isdir(item_path):
        shutil.rmtree(item_path)

sizes = [33]
lattices = ["triangular"]

for L, lat in zip(sizes, lattices):
    for M in [6, 10, 15, 20, 30]:
        for run in range(20):
            sp = {"M": M, "L": L, "lat": lat, "run": run+1}
            job = project.open_job(sp)
            job.init()
            print(job)

files = glob.glob(os.path.join(str(RESULTS), "*"))
for f in files:
    if os.path.isfile(f): 
        os.remove(f)
