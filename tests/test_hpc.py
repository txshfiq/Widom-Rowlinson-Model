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


@pytest.mark.parametrize("limit", [None, 1, 10, 0, -1])
@pytest.mark.parametrize("execute", [False, True])
def test_submission_limit(tmp_path, monkeypatch, limit, execute):
    from widom_rowlinson import hpc, paths
    monkeypatch.setattr(paths, "require_data", lambda: tmp_path)
    monkeypatch.setattr(paths, "RESULTS", tmp_path)
    monkeypatch.setattr(hpc, "select", lambda action, workspace: ["job1", "job2"])
    calls = []
    monkeypatch.setattr(hpc.subprocess, "run", lambda cmd, **kw: calls.append(cmd))
    args = ["submit", "run_simulation", "--cluster", "greatlakes", "--account", "test"]
    if limit is not None:
        args += ["--limit", str(limit)]
    if execute:
        args.append("--execute")
    if limit is not None and limit < 1:
        with pytest.raises(SystemExit):
            hpc.main(args)
        assert not calls
        return
    hpc.main(args)
    expected = ["row", "submit", "--cluster", "greatlakes", "--action", "run_simulation"]
    if limit is not None:
        expected += ["-n", str(limit)]
    if not execute:
        expected.append("--dry-run")
    assert calls == [expected + ["job1", "job2"]]
