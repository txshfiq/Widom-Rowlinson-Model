from pathlib import Path
import subprocess
import pytest
from widom_rowlinson import reset
from widom_rowlinson.initialization import simulation_statepoints, density_statepoints, sweep_statepoints

@pytest.mark.parametrize("action,factory,output", [
    ("run_simulation", simulation_statepoints, "sampling/crystal_L18_M30_z0-500_triangular_run1.npy"),
    ("sweep", sweep_statepoints, "sampling/sweeping/old.npy"),
    ("densities", density_statepoints, "freeEnergy/triangular/M6/run_1.npz"),
])
def test_fresh_selective(tmp_path, monkeypatch, action, factory, output):
    import signac
    storage = tmp_path / "storage"
    storage.mkdir()
    root = tmp_path / "data"
    root.symlink_to(storage, target_is_directory=True)
    project = signac.init_project(str(root))
    old = dict(next(factory()))
    old["M"] = 99
    job = project.open_job(old).init()
    other = project.open_job({"unrelated": True}).init()
    p = root / output
    p.parent.mkdir(parents=True)
    p.write_bytes(b"old")
    keep = root / "movies" / "keep"
    keep.parent.mkdir()
    keep.write_bytes(b"keep")
    (tmp_path / ".row").mkdir()
    (tmp_path / ".row" / "state").write_text("old")
    monkeypatch.setattr(reset, "assert_idle", lambda: None)
    assert reset.fresh_initialize(action, [next(factory())], root, tmp_path, yes=True) == 1
    assert not p.exists()
    assert not Path(job.path).exists()
    assert Path(other.path).exists()
    assert keep.read_bytes() == b"keep"
    assert root.is_symlink()
    archive = next((root / ".wr-archive").iterdir())
    assert (archive / "data" / output).read_bytes() == b"old"
    assert (archive / "row-state" / "state").read_text() == "old"

def test_queue_refusal(tmp_path, monkeypatch):
    monkeypatch.setattr(reset.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout="123\n"))
    with pytest.raises(RuntimeError, match="jobs exist"):
        reset.fresh_initialize("run_simulation", [next(simulation_statepoints())], tmp_path, tmp_path, yes=True)
    assert not list(tmp_path.iterdir())
