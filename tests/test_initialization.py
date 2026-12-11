import json
from pathlib import Path

import numpy as np
import pytest

from widom_rowlinson.initialization import (
    simulation_statepoints, density_statepoints, sweep_statepoints, initialize, main,
)


@pytest.mark.parametrize("factory,expected", [
    (simulation_statepoints, [
        {"z": float(z), "M": 30, "L": L, "lat": "triangular", "run": r, "param": "crystal"}
        for L in [18, 27, 36, 45, 54]
        for z in np.round(np.linspace(0.5, 1.5, 30), 3)
        for r in range(1, 11)
    ]),
    (density_statepoints, [
        {"M": M, "L": 33, "lat": "triangular", "run": r}
        for M in [6, 10, 15, 20, 30] for r in range(1, 21)
    ]),
    (sweep_statepoints, [
        {"z": z, "M": M, "lat": "bathroom", "L": 24}
        for M in range(2, 12) for z in np.linspace(0.01, 14, 240)
    ]),
])
def test_original_grid(factory, expected):
    points = list(factory())
    assert points == expected
    assert len({json.dumps(p, sort_keys=True) for p in points}) == len(points)


def snapshot(root):
    return {str(p.relative_to(root)): p.read_bytes()
            for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("broken", [False, True])
def test_missing_root(tmp_path, broken):
    root = tmp_path / "missing"
    if broken:
        root.symlink_to(tmp_path / "absent", target_is_directory=True)
    with pytest.raises(FileNotFoundError):
        initialize(density_statepoints(), root)
    assert not root.exists()
    assert root.is_symlink() == broken


def test_dry_run(tmp_path):
    (tmp_path / "sentinel").write_bytes(b"keep")
    before = snapshot(tmp_path)
    main(sweep_statepoints, ["--data-root", str(tmp_path), "--dry-run"])
    assert snapshot(tmp_path) == before
    assert not (tmp_path / "workspace").exists()


@pytest.mark.parametrize("symlink", [False, True])
def test_additive_and_repeatable(tmp_path, symlink):
    import signac

    target = tmp_path / "storage"
    target.mkdir()
    root = target
    if symlink:
        root = tmp_path / "data"
        root.symlink_to(target, target_is_directory=True)
    project = signac.init_project(str(root))
    unrelated = project.open_job({"unrelated": True}).init()
    unrelated.doc["keep"] = 123
    Path(unrelated.fn("result.txt")).write_bytes(b"old result")
    points = list(density_statepoints())[:2]
    existing = project.open_job(points[0]).init()
    existing.doc["keep"] = 456
    Path(existing.fn("trajectory.npy")).write_bytes(b"old trajectory")
    for folder in ["sampling", "sampling/sweeping", "results", "freeEnergy", "movies"]:
        d = root / folder
        d.mkdir(parents=True, exist_ok=True)
        (d / "sentinel").write_bytes(b"preserve")
    before = snapshot(root)
    assert initialize(points, root) == 2
    after = snapshot(root)
    assert all(after.get(p) == content for p, content in before.items())
    assert len(signac.get_project(str(root))) == 3
    assert initialize(points, root) == 2
    assert snapshot(root) == after
    assert root.is_symlink() == symlink
