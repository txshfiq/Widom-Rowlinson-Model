"""Archive all Signac jobs but only the selected experiment's resettable outputs."""
import getpass
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from widom_rowlinson.hpc import matches
from widom_rowlinson.initialization import initialize


def assert_idle():
    # Conservative: refuse if any job belonging to this user is queued.
    result = subprocess.run(["squeue", "-h", "-u", getpass.getuser(), "-o", "%i"],
                            check=True, capture_output=True, text=True)
    if result.stdout.strip():
        raise RuntimeError("Pending/running jobs exist; wait before resetting experiments.")


def reset_plan(action, root, points, *, force_unlock=False):
    root = Path(root)
    workspace = root / "workspace"
    sampling = root / "sampling"
    results = root / "results"
    low_fugacity = root / "LowFugacity"
    for directory in (
        workspace,
        sampling,
        results,
        root / "freeEnergy",
        sampling / "sweeping",
        low_fugacity,
    ):
        if directory.is_symlink():
            raise RuntimeError(f"Unexpected nested symlink: {directory}")
    # Simulation outputs live directly in sampling; sweeps use a separate subtree.
    selected = []
    if action == "densities":
        lattices = {sp["lat"] for sp in points}
        if any(not isinstance(lat, str) or not lat or lat == ".." or Path(lat).name != lat
               for lat in lattices):
            raise ValueError("Invalid lattice name")
        directories = [root / "freeEnergy" / lat for lat in sorted(lattices)]
    elif action == "sweep":
        directories = [sampling / "sweeping"]
    elif action == "run_simulation":
        directories = [sampling]
    elif action == "low_z_densities":
        directories = [low_fugacity]
    else:
        raise ValueError("Unknown action")

    pattern = "*.wr-lock" if action == "run_simulation" else "**/*.wr-lock"
    for directory in directories:
        if directory.is_symlink():
            raise RuntimeError(f"Unexpected nested symlink: {directory}")
        for lock in directory.glob(pattern):
            if not force_unlock:
                raise RuntimeError(f"Cannot reset {action}: inspect {lock}. "
                                   "Use --force-unlock only if the writer has stopped.")
            print(f"Stale lock to archive: {lock}")
            # Sweep and density locks move with their containing directories.
            if action in ("run_simulation", "low_z_densities"):
                selected.append(lock)
    if workspace.exists():
        for job in sorted(workspace.iterdir()):
            if job.is_symlink():
                raise RuntimeError(f"Unexpected workspace symlink: {job}")
            sp = job / "signac_statepoint.json"
            if sp.is_symlink():
                raise RuntimeError(f"Unexpected statepoint symlink: {sp}")
            if sp.is_file():
                selected.append(job)
    if action == "run_simulation":
        for pattern in ("crystal_L*_M*_z*_*_run*.npy", "demixed_L*_M*_z*_*_run*.npy"):
            selected.extend(sorted(sampling.glob(pattern)))
    elif action in ("sweep", "densities"):
        selected.extend(directory for directory in directories if directory.exists())
    # Low-z resets archive only workspace jobs, preserving outputs and logs.
    if action != "low_z_densities":
        selected.extend(sorted(results.glob(action + "-*.out")))
    if any(p.is_symlink() for p in selected):
        raise RuntimeError("Unexpected symlink in reset plan")
    return selected


def fresh_initialize(action, points, root, repo, *, yes=False, force_unlock=False):
    root, repo = Path(root), Path(repo)
    points = list(points)
    if not points or not all(matches(action, sp) for sp in points):
        raise ValueError("Empty or mismatched experiment grid")
    # Validate Signac identities before moving any existing files.
    import signac
    for sp in points:
        json.dumps(sp, allow_nan=False)
    assert_idle()
    selected = reset_plan(action, root, points, force_unlock=force_unlock)
    row_state = repo / ".row"
    if row_state.is_symlink():
        raise RuntimeError("Unexpected .row symlink")
    print(f"Fresh {action}: {len(points)} requested jobs; {len(selected)} existing paths to archive.")
    if (selected or row_state.exists()) and not yes:
        prompt = f"Archive all workspace jobs, reset {action} outputs as applicable, and clear the Row cache? [y/N]: "
        if input(prompt).strip().lower() not in ("y", "yes"):
            raise SystemExit("Cancelled; no changes made.")
    assert_idle()
    # No concurrent submissions or writers are permitted during this operation.
    # Archive is outside active sampling/workspace directories.
    if selected or row_state.exists():
        base = root / ".wr-archive"
        if base.is_symlink():
            raise RuntimeError("Unexpected archive symlink")
        base.mkdir(exist_ok=True)
        archive = Path(tempfile.mkdtemp(prefix=action + "-", dir=base))
        print(f"Archive: {archive}", flush=True)
        for source in selected:
            destination = archive / "data" / source.relative_to(root)
            destination.parent.mkdir(parents=True, exist_ok=True)
            source.rename(destination)
        if row_state.exists():
            shutil.move(str(row_state), str(archive / "row-state"))
    for folder in ("workspace", "sampling", "sampling/sweeping", "results", "freeEnergy", "movies"):
        (root / folder).mkdir(parents=True, exist_ok=True)
    return initialize(points, root)
