"""Compare against the original Anvil reference (same scientific environment)."""
import json
from pathlib import Path

import pytest
from baseline_probe import sample
from widom_rowlinson.lattice.arch_lattices import gen_lattice

REFERENCE = json.loads((Path(__file__).parent / "fixtures/anvil_baseline.json").read_text())


@pytest.mark.parametrize("key", sorted(REFERENCE["graphs"]))
def test_reference_graph(key):
    lat, periodic = key.split(":")
    actual = gen_lattice(lat, [6, 6], periodic == "True").adjacency_list()
    assert [[int(k) for k in row] for row in actual] == REFERENCE["graphs"][key]


@pytest.mark.parametrize("key", sorted(REFERENCE["runs"]))
def test_reference_run(key):
    lat, method = key.split(":")
    assert sample(method, lat) == REFERENCE["runs"][key]
