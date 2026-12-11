"""Schema-aware Row selection and guarded dispatch (no scientific changes)."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from widom_rowlinson import paths

SCHEMAS = {
    "run_simulation": {"z", "M", "L", "lat", "run", "param"},
    "sweep": {"z", "M", "L", "lat"},
    "densities": {"M", "L", "lat", "run"},
}
SCRIPTS = {"run_simulation": "simulation.py", "sweep": "sweeper.py", "densities": "densities.py"}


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
            p.add_argument("--limit", type=int, default=1)
            p.add_argument("--execute", action="store_true", help="Actually submit; default is dry run.")
    args = parser.parse_args(argv)
    paths.require_data()
    if args.mode == "run":
        sp = read_statepoint(paths.WORKSPACE, args.directory)
        subprocess.run(simulation_command(args.action, args.directory, sp), cwd=paths.ROOT, check=True)
        return
    ids = select(args.action, paths.WORKSPACE)
    if args.mode == "select":
        print("\n".join(ids))
        return
    if args.limit < 1:
        parser.error("--limit must be positive")
    if not ids:
        parser.error("No matching jobs; refusing unfiltered submission")
    if not paths.RESULTS.is_dir():
        parser.error("Existing data/results directory required for scheduler logs")
    env = os.environ.copy()
    env["SBATCH_ACCOUNT"] = args.account
    env["PYTHONPATH"] = str(paths.ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    cmd = ["row", "--cluster", args.cluster, "submit", "--action", args.action, "-n", str(args.limit)]
    if not args.execute:
        cmd.append("--dry-run")
    subprocess.run(cmd + ids, cwd=paths.ROOT, env=env, check=True)


if __name__ == "__main__":
    main()
