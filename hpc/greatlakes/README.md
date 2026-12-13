# Great Lakes

Activate the existing wr_lattice environment and use Row 1.0.1. From repository root:
```bash
eval "$(micromamba shell hook --shell bash)"
micromamba activate wr_lattice
export PYTHONPATH="$PWD/src"
python -m widom_rowlinson.hpc submit run_simulation --cluster greatlakes --account "$WR_ACCOUNT"
```
Set WR_ACCOUNT privately to your actual allocation. Default is dry run for all eligible matching jobs. Use --limit 1 for a single-job preview or --limit N to cap submissions. Verify the local Row cluster name, partition, account and resources before adding --execute. Preserve the existing external-storage data symlink. A short live simulation completed successfully, with Row completion tracking and resubmission prevention verified.

See [Phase 8 gates](../../docs/phase-8-validation.md). Use a distinct environment name for fresh installation. Do not bypass the guarded wrapper.

After every checkout change, refresh PYTHONPATH and verify the imported root before submission:
```bash
export PYTHONPATH="$PWD/src"
python -c 'from pathlib import Path; from widom_rowlinson import paths; assert paths.ROOT == Path.cwd().resolve()'
```
See the [release notes](../../docs/release-v1.0.0.md) for remaining limitations.
