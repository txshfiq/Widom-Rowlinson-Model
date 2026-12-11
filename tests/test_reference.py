"""Compare against the original Anvil reference (same scientific environment)."""
import json
import os
import numpy as np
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
    compare_run(sample(method, lat), REFERENCE["runs"][key],
                portable=os.environ.get("WR_REFERENCE_MODE") == "portable")


def compare_run(actual, expected, *, portable=False):
    if not portable:
        assert actual == expected
        return
    assert actual.keys() == expected.keys()
    assert {k: v for k, v in actual.items() if k != "observables"} == {
        k: v for k, v in expected.items() if k != "observables"}
    a, b = np.asarray(actual["observables"]), np.asarray(expected["observables"])
    assert a.shape == b.shape
    i = expected["columns"].index("demixed")
    np.testing.assert_array_equal(np.delete(a, i, axis=1), np.delete(b, i, axis=1))
    np.testing.assert_allclose(a[:, i], b[:, i], rtol=0, atol=1e-15, equal_nan=False)


def test_portable_policy():
    import copy
    expected = REFERENCE["runs"]["square:new"]
    actual = copy.deepcopy(expected)
    i = expected["columns"].index("demixed")
    actual["observables"][0][i] += 1e-16
    compare_run(actual, expected, portable=True)
    with pytest.raises(AssertionError):
        compare_run(actual, expected)
    actual["observables"][0][i] += 1e-10
    with pytest.raises(AssertionError):
        compare_run(actual, expected, portable=True)
    actual = copy.deepcopy(expected)
    actual["states"] = []
    with pytest.raises(AssertionError):
        compare_run(actual, expected, portable=True)

