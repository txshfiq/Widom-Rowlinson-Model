# Anvil

Activate the existing wr_lattice environment and use Row 1.0.1. From repository root:
```bash
conda activate wr_lattice
export PYTHONPATH="$PWD/src"
python -m widom_rowlinson.hpc submit run_simulation --cluster anvil --account "$WR_ACCOUNT"
```
Set WR_ACCOUNT privately to your actual allocation. Default is dry run, one job. Review the generated script and confirm the account (passed through SBATCH_ACCOUNT), partition and resources before adding --execute. Preserve the existing scratch data symlink. Do not run against production until backups and Phase 8 checks are complete.

See [Phase 8 gates](../../docs/phase-8-validation.md). Use a distinct environment name for fresh installation. Do not bypass the guarded wrapper.
