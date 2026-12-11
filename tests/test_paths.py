from pathlib import Path
import pytest
from widom_rowlinson import paths


def test_repository_paths(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert paths.ROOT == Path(paths.__file__).resolve().parents[2]
    assert paths.DATA == paths.ROOT / "data"
    assert paths.WORKSPACE == paths.DATA / "workspace"
    assert paths.SAMPLING == paths.DATA / "sampling"
    assert paths.RESULTS == paths.DATA / "results"
    assert paths.FREE_ENERGY == paths.DATA / "freeEnergy"
    assert paths.MOVIES == paths.DATA / "movies"
    assert paths.SWEEPING == paths.SAMPLING / "sweeping"


@pytest.mark.parametrize("kind", ["directory", "symlink", "broken", "missing"])
def test_data_root(monkeypatch, tmp_path, kind):
    data = tmp_path / "data"
    target = tmp_path / "target"
    if kind == "directory":
        data.mkdir()
    elif kind in ("symlink", "broken"):
        if kind == "symlink":
            target.mkdir()
        data.symlink_to(target, target_is_directory=True)
    monkeypatch.setattr(paths, "DATA", data)
    if kind in ("directory", "symlink"):
        assert paths.require_data() == data
    else:
        with pytest.raises(FileNotFoundError):
            paths.require_data()
    assert data.is_symlink() == (kind in ("symlink", "broken"))
    assert data.exists() == (kind in ("directory", "symlink"))
