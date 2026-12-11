import json
import subprocess

from widom_rowlinson.paths import ROOT


def test_historical_manifest():
    manifest = json.loads((ROOT / "docs/baseline-tree.json").read_text())
    tree = subprocess.check_output(["git", "ls-files", "-s", "-z"], cwd=ROOT)
    current = {}
    for entry in tree.split(b"\0"):
        if entry:
            metadata, path = entry.decode().split("\t", 1)
            mode, sha, stage = metadata.split()
            current[path] = (mode, sha)
    count = 0
    for item in manifest["files"]:
        path = item["path"]
        if path.startswith("src/tests/density/"):
            dest = "datasets/historical_density/" + path.removeprefix("src/tests/density/")
        elif path.startswith("src/lattice/adj-lists/"):
            dest = "legacy/cpp/adj-lists/" + path.removeprefix("src/lattice/adj-lists/")
        elif path.startswith("include/"):
            dest = "legacy/cpp/" + path
        elif path == "src/main.cpp":
            dest = "legacy/cpp/main.cpp"
        elif path in ("main", "main_testing"):
            dest = "legacy/cpp/bin/" + path
        elif path == "bin/main_testing":
            dest = "legacy/cpp/bin/original-bin/main_testing"
        else:
            continue
        assert current[dest] == (item["mode"], item["sha"]), dest
        count += 1
    assert count >= 206


def test_ignore_rules():
    for path in ["data", ".row/new-cache", "src/__pycache__/new.pyc", ".vscode/local.json", "workflow.local.toml"]:
        result = subprocess.run(["git", "check-ignore", "--no-index", "-q", path], cwd=ROOT)
        assert result.returncode == 0, path
    result = subprocess.run(["git", "check-ignore", "--no-index", "-q", "workflow.toml"], cwd=ROOT)
    assert result.returncode == 1
