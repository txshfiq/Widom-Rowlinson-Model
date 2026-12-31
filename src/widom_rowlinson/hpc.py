"""Schema-aware Row selection and guarded dispatch (no scientific changes)."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

from widom_rowlinson import paths

SCHEMAS = {
    "run_simulation": {"z", "M", "L", "lat", "run", "param"},
    "sweep": {"z", "M", "L", "lat"},
    "densities": {"M", "L", "lat", "run"},
    "low_z_densities": {"z", "M", "lat"}
}
SCRIPTS = {"run_simulation": "simulation.py", "sweep": "sweeper.py", "densities": "densities.py", "low_z_densities": "low_z_density.py"}


def matches(action, sp):
    return isinstance(sp, dict) and set(sp) == SCHEMAS[action]


def read_statepoint(workspace, directory):
    if Path(directory).name != directory or directory in ("", ".", ".."):
        raise ValueError("Expected a workspace directory ID")
    return json.loads((workspace / directory / "signac_statepoint.json").read_text())


def select(action, workspace):
    return [p.name for p in sorted(workspace.iterdir())
            if p.is_dir() and (p / "signac_statepoint.json").is_file()
            and matches(action, read_statepoint(workspace, p.name))]


def simulation_command(action, directory, sp):
    if not matches(action, sp):
        raise ValueError(f"Statepoint does not match {action}: {directory}")
    command = [sys.executable, str(paths.ROOT / "simulations" / SCRIPTS[action])]
    for key in ("z", "M", "L", "lat", "run", "param"):
        if key in sp:
            command.extend(["-" + key, str(sp[key])])
    return command + ["--action", "sweep" if action == "densities" else action, directory]


def output_path(action, sp):
    lat = sp["lat"]
    if not isinstance(lat, str) or not lat or Path(lat).name != lat:
        raise ValueError("Invalid lattice name")

    if action == "low_z_densities":
        z = f"{float(sp['z']):.7f}".replace(".", "-")
        return (
            paths.DATA
            / "LowFugacity"
            / lat
            / f"M{int(sp['M'])}"
            / f"z_{z}.txt"
        )

    M, L = int(sp["M"]), int(sp["L"])
    if action == "densities":
        return paths.FREE_ENERGY / lat / f"M{M}" / f"run_{int(sp['run'])}L_{int(sp['L'])}.npz"
    z = f"{float(sp['z']):.3f}".replace(".", "-")
    if action == "sweep":
        return paths.SWEEPING / f"M{M}_z{z}_lat-{lat}.npy"
    param = sp["param"]
    if param not in ("crystal", "demixed"):
        raise ValueError("Invalid order parameter")
    return paths.SAMPLING / f"{param}_L{L}_M{M}_z{z}_{lat}_run{int(sp['run'])}.npy"


def validate_output(action, output):
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f"Expected output missing or empty: {output}")

    if action == "low_z_densities":
        try:
            rho = float(output.read_text(encoding="utf-8").strip())
        except ValueError as exc:
            raise ValueError("Low-z output is not a valid scalar density") from exc

        if not math.isfinite(rho) or not 0.0 <= rho <= 1.0:
            raise ValueError(f"Invalid density value: {rho}")
        return

    import numpy as np
    loaded = np.load(output, allow_pickle=False)
    if action == "densities":
        with loaded as archive:
            if set(archive.files) != {"keys", "low", "high"}:
                raise ValueError("Unexpected density archive keys")
            arrays = [archive[k] for k in ("keys", "low", "high")]
            if not arrays[0].size or any(a.shape != arrays[0].shape for a in arrays):
                raise ValueError("Unexpected density archive shape")
    elif loaded.shape != ((4,) if action == "sweep" else (3,)):
        raise ValueError("Unexpected output shape")


def write_completion_marker(action, directory, sp, output, marker):
    with output.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    with marker.open("x") as stream:
        json.dump(
            {
                "action": action,
                "statepoint": sp,
                "output": str(output.relative_to(paths.DATA)),
                "sha256": digest,
            },
            stream,
        )


def guarded_run(action, directory, sp):
    command = simulation_command(action, directory, sp)
    output = output_path(action, sp)
    output.parent.mkdir(parents=True, exist_ok=True)
    lock = output.with_name(output.name + ".wr-lock")
    marker = paths.WORKSPACE / directory / f"{action}.complete.json"
    # Exclusive lock shared by all wrapper jobs targeting the same filename.
    # A stale lock is deliberately retained after abrupt process termination.
    lock.mkdir()
    try:
        if os.path.lexists(marker):
            raise FileExistsError(f"Existing output or completion record: {output}")

        if os.path.lexists(output):
            if action != "low_z_densities" or not output.is_file():
                raise FileExistsError(f"Existing output or completion record: {output}")
            # A workspace-only reset removes the marker but deliberately
            # preserves valid low-z data. Re-register that data without
            # rerunning or overwriting the simulation.
            validate_output(action, output)
            write_completion_marker(action, directory, sp, output, marker)
            return

        subprocess.run(command, cwd=paths.ROOT, check=True)
        validate_output(action, output)
        write_completion_marker(action, directory, sp, output, marker)
    finally:
        lock.rmdir()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for mode in ("select", "submit", "run"):
        p = sub.add_parser(mode)
        p.add_argument("action", choices=SCHEMAS)
        if mode == "run":
            p.add_argument("directory")
        if mode == "submit":
            p.add_argument("--cluster", choices=("anvil", "greatlakes"), required=True)
            p.add_argument("--account", required=True)
            p.add_argument("--limit", type=int, help="Maximum jobs to submit; default is all eligible jobs.")
            p.add_argument("--execute", action="store_true", help="Actually submit; default is dry run.")
    args = parser.parse_args(argv)
    paths.require_data()
    if args.mode == "run":
        sp = read_statepoint(paths.WORKSPACE, args.directory)
        guarded_run(args.action, args.directory, sp)
        return
    ids = select(args.action, paths.WORKSPACE)
    if args.mode == "select":
        print("\n".join(ids))
        return
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if not ids:
        parser.error("No matching jobs; refusing unfiltered submission")
    if not paths.RESULTS.is_dir():
        parser.error("Existing data/results directory required for scheduler logs")
    env = os.environ.copy()
    env["SBATCH_ACCOUNT"] = args.account
    env["PYTHONPATH"] = str(paths.ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    cmd = ["row", "submit", "--cluster", args.cluster, "--action", args.action]
    if args.limit is not None:
        cmd.extend(["-n", str(args.limit)])
    if not args.execute:
        cmd.append("--dry-run")
    subprocess.run(cmd + ids, cwd=paths.ROOT, env=env, check=True)


if __name__ == "__main__":
    main()
