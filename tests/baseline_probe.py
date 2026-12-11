"""Emit a small scientific snapshot to stdout, never write research data."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np
from widom_rowlinson.core import LatticeSimulation, binder_cumulant, susceptibility
from widom_rowlinson.lattice.arch_lattices import gen_lattice

LATTICES = ("square", "triangular", "hexagonal", "kagome", "leaf", "ruby",
            "star", "SHD", "trellis", "bathroom", "snub")


def sample(method, lat="square"):
    # Control Python and legacy NumPy RNGs in the test harness only.
    random.seed(7)
    np.random.seed(7)
    sim = LatticeSimulation(1.2, 6, 3, lat, p=0.8,
                            rng=np.random.Generator(np.random.Philox(7)),
                            param=["crystal", "demixed"])
    initial = sim.lattice.tolist()
    frame, _, states = sim.run(24, 8, sim_type=method, save_states=True)
    return {
        "adjacency": [[int(k) for k in row] for row in sim.adjacency_list],
        "coloring": [[int(k), int(v)] for k, v in sim.sublattices_dict.items()],
        "update_order": [[int(k), v.tolist()] for k, v in sim.sublattices.items()],
        "initial": initial, "final": sim.lattice.tolist(),
        "states": states.tolist(), "columns": list(frame.columns),
        "observables": frame.to_numpy().tolist(),
        "binder": float(binder_cumulant(frame["crystal"].to_numpy())),
        "susceptibility": float(susceptibility(frame["crystal"].to_numpy(), 3, 6, "crystal")),
    }


if __name__ == "__main__":
    graphs = {f"{lat}:{periodic}": [[int(k) for k in row] for row in
              gen_lattice(lat, [6, 6], periodic).adjacency_list()]
              for lat in LATTICES for periodic in (True, False)}
    print(json.dumps({"graphs": graphs, "runs": {
        f"{lat}:{method}": sample(method, lat)
        for lat in ("square", "triangular") for method in ("old", "new")
    }}, sort_keys=True, allow_nan=False))
