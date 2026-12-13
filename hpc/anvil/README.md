# Anvil

Activate the existing wr_lattice environment and use Row 1.0.1. From repository root:
```bash
conda activate wr_lattice
export PYTHONPATH="$PWD/src"
python -m widom_rowlinson.hpc submit run_simulation --cluster anvil --account "$WR_ACCOUNT"
```
Set WR_ACCOUNT privately to your actual allocation. Default is dry run for all eligible matching jobs. Use --limit 1 for a single-job preview or --limit N to cap submissions. Review the generated script and confirm the account (passed through SBATCH_ACCOUNT), partition and resources before adding --execute. Preserve the existing scratch data symlink. Anvil dry runs and regression tests passed; live smoke completion is unconfirmed. Follow the preservation guidance before production use.

See [Phase 8 gates](../../docs/phase-8-validation.md). Use a distinct environment name for fresh installation. Do not bypass the guarded wrapper.

After every checkout change, refresh PYTHONPATH and verify the imported root before submission:
```bash
export PYTHONPATH="$PWD/src"
python -c 'from pathlib import Path; from widom_rowlinson import paths; assert paths.ROOT == Path.cwd().resolve()'
```
See the [release notes](../../docs/release-v1.0.0.md) for remaining limitations.
