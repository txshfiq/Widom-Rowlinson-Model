# init.py for wr_lattice
import numpy as np
import signac
import os
import shutil
import glob

project = signac.init_project("data/")

directory = "data/workspace"

for item in os.listdir(directory):
    item_path = os.path.join(directory, item)
    if os.path.isdir(item_path):
        shutil.rmtree(item_path)

sizes = [15, 15]
lattices = ["SHD", "star"]

for L, lat in zip(sizes, lattices):
    for M in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]:
        sp = {"M": M, "L": L, "lat": lat}
        job = project.open_job(sp)
        job.init()
        print(job)

files = glob.glob(os.path.join("data/results/", "*"))
for f in files:
    if os.path.isfile(f): 
        os.remove(f)
