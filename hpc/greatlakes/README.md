# Great Lakes

Activate the existing wr_lattice environment and use Row 1.0.1. From repository root:
```bash
eval "$(micromamba shell hook --shell bash)"
micromamba activate wr_lattice
export PYTHONPATH="$PWD/src"
python -m widom_rowlinson.hpc submit run_simulation --cluster greatlakes --account "$WR_ACCOUNT"
```
Set WR_ACCOUNT privately to your actual allocation. Default is dry run, one job. Verify the local Row cluster name, partition, account and resources before adding --execute. Preserve the existing data directory. No live submission has been validated.

See [Phase 8 gates](../../docs/phase-8-validation.md). Use a distinct environment name for fresh installation. Do not bypass the guarded wrapper.
