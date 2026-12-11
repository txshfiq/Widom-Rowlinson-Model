import json
import tomllib
from pathlib import Path

import pytest

from widom_rowlinson.hpc import SCHEMAS, select, simulation_command
from widom_rowlinson.initialization import simulation_statepoints, density_statepoints, sweep_statepoints
from widom_rowlinson.paths import ROOT


@pytest.mark.parametrize("action,factory", [
    ("run_simulation", simulation_statepoints),
    ("densities", density_statepoints),
    ("sweep", sweep_statepoints),
])
def test_mixed_workspace(tmp_path, action, factory):
    for name, f in [("run_simulation", simulation_statepoints), ("densities", density_statepoints), ("sweep", sweep_statepoints)]:
        d = tmp_path / name
        d.mkdir()
        (d / "signac_statepoint.json").write_text(json.dumps(next(f())))
    assert select(action, tmp_path) == [action]
    sp = next(factory())
    cmd = simulation_command(action, action, sp)
    assert cmd[-1] == action
    for key, value in sp.items():
        assert cmd[cmd.index("-" + key) + 1] == str(value)
    with pytest.raises(ValueError):
        simulation_command(action, "wrong", {"unrelated": True})


def test_workflow():
    workflow = tomllib.loads((ROOT / "workflow.toml").read_text())
    assert {a["name"] for a in workflow["action"]} == set(SCHEMAS)
    assert [a["resources"]["walltime"]["per_directory"] for a in workflow["action"]] == ["06:00:00", "6:00:00", "7:00:00"]
    assert all("account" not in v for v in workflow["default"]["action"]["submit_options"].values())
    assert all("{directory}" in a["command"] for a in workflow["action"])
