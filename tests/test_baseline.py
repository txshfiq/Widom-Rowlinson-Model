"""Small scientific checks against the original implementation."""
import random

import numpy as np
import pytest

from widom_rowlinson.core import LatticeSimulation, binder_cumulant, susceptibility
from widom_rowlinson.lattice.arch_lattices import gen_lattice

LATTICES = {"square": 1, "triangular": 1, "hexagonal": 2,
            "kagome": 3, "leaf": 6, "ruby": 6, "star": 6,
            "SHD": 12, "trellis": 2, "bathroom": 4, "snub": 4}


@pytest.mark.parametrize("lat,sites", LATTICES.items())
@pytest.mark.parametrize("periodic", [True, False])
def test_graph(lat, sites, periodic):
    adj = gen_lattice(lat, [6, 6], periodic).adjacency_list()
    assert len(adj) == 36 * sites
    for i, neighbors in enumerate(adj):
        assert i not in neighbors
        for k in neighbors:
            assert 0 <= k < len(adj)
            assert i in adj[k]


def test_estimators():
    data = np.array([1., 2., 3.])
    assert binder_cumulant(data) == pytest.approx(1 - 98 / (3 * 3 * (14 / 3)**2))
    assert susceptibility(data, 2, 4, "crystal") == pytest.approx(np.var(data) * 4**1.75)
    assert susceptibility(data, 5, 4, "demixed") == pytest.approx(np.var(data))


@pytest.mark.parametrize("method", ["old", "new"])
def test_short_run(method):
    from baseline_probe import sample
    first = sample(method)
    second = sample(method)
    assert first == second, "Check coloring and RNG reproducibility before refactoring"
    adj = first["adjacency"]
    for state in first["states"] + [first["final"]]:
        assert all(0 <= v <= 3 for v in state)
        for i, neighbors in enumerate(adj):
            assert all(not state[i] or not state[k] or state[i] == state[k]
                       for k in neighbors)
    assert first["columns"] == ["density", "crystal", "demixed"]
    assert len(first["observables"]) == 16
    assert len(first["states"]) == 24
    assert np.isfinite(first["observables"]).all()


def test_observables():
    random.seed(7)
    sim = LatticeSimulation(1.2, 6, 3, rng=np.random.Generator(np.random.Philox(7)))
    empty = np.zeros_like(sim.lattice)
    assert sim.density(empty) == 0
    assert sim.demixed(empty) == 0
    assert sim.crystal(empty) == 0
    full = np.ones_like(empty)
    assert sim.density(full) == 1
    assert sim.demixed(full) == pytest.approx(1)
    assert sim.crystal(full) == pytest.approx(0)
