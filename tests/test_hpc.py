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


@pytest.mark.parametrize("action,factory", [
    ("run_simulation", simulation_statepoints),
    ("sweep", sweep_statepoints),
    ("densities", density_statepoints),
])
def test_guarded_output(tmp_path, monkeypatch, action, factory):
    import numpy as np
    from widom_rowlinson import hpc, paths
    root = tmp_path / "data"
    for name, value in {
        "DATA": root, "WORKSPACE": root / "workspace",
        "SAMPLING": root / "sampling", "SWEEPING": root / "sampling/sweeping",
        "FREE_ENERGY": root / "freeEnergy",
    }.items():
        monkeypatch.setattr(paths, name, value)
    sp = next(factory())
    directory = "job"
    (paths.WORKSPACE / directory).mkdir(parents=True)
    output = hpc.output_path(action, sp)
    calls = []
    def fake_run(*args, **kwargs):
        calls.append(1)
        if action == "densities":
            np.savez(output, keys=[1], low=[2], high=[3])
        else:
            np.save(output, np.zeros(4 if action == "sweep" else 3))
    monkeypatch.setattr(hpc.subprocess, "run", fake_run)
    hpc.guarded_run(action, directory, sp)
    marker = paths.WORKSPACE / directory / f"{action}.complete.json"
    assert json.loads(marker.read_text())["statepoint"] == sp
    original = output.read_bytes()
    with pytest.raises(FileExistsError):
        hpc.guarded_run(action, directory, sp)
    assert output.read_bytes() == original
    assert len(calls) == 1
    assert not output.with_name(output.name + ".wr-lock").exists()
    marker.unlink()
    with pytest.raises(FileExistsError):
        hpc.guarded_run(action, directory, sp)
    assert len(calls) == 1
    output.unlink()
    lock = output.with_name(output.name + ".wr-lock")
    lock.mkdir()
    with pytest.raises(FileExistsError):
        hpc.guarded_run(action, directory, sp)
    assert len(calls) == 1
    lock.rmdir()
    def fail(*args, **kwargs):
        raise RuntimeError("failed simulation")
    monkeypatch.setattr(hpc.subprocess, "run", fail)
    with pytest.raises(RuntimeError):
        hpc.guarded_run(action, directory, sp)
    assert not marker.exists()
    assert not lock.exists()
