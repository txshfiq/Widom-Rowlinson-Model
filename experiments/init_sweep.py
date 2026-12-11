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

for M in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]:
    for z in np.linspace(0.01, 14, 240):
        sp = {"z": z, "M": M, "lat": "bathroom", "L": 24}
        job = project.open_job(sp)
        job.init()
        print(job)


files = glob.glob(os.path.join(str(SWEEPING), "*"))
for f in files:
    if os.path.isfile(f): 
        os.remove(f)

files = glob.glob(os.path.join(str(RESULTS), "*"))
for f in files:
    if os.path.isfile(f): 
        os.remove(f)
