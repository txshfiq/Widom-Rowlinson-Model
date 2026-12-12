# Phase 8 validation gates

Anvil: Conda, Python 3.12.14, NumPy 2.5.2; Great Lakes: Micromamba, Python 3.12.13, NumPy 2.4.6. Both Row 1.0.1 and Signac 2.4.1. At phase 7 Anvil passed 71 tests; Great Lakes passed 68, with six demixed values differing by at most 1.1102230246251565e-16. All four sampled trajectories matched exactly. Strict reference remains default; WR_REFERENCE_MODE=portable permits only demixed absolute error <= 1e-15, zero relative tolerance. Original fixture unchanged.

Row submit options follow the submit subcommand. Completion records are per action and contain output SHA256, statepoint and path. Wrapper locks are exclusive per output filename; existing outputs or markers are refused. Legacy outputs are never adopted automatically. Failed/partial outputs and stale locks require manual review; never delete them automatically. Direct simulation CLI and legacy writers bypass this guard; do not run concurrently. A marker is not proof of continuing output integrity; verify its digest before reuse. Existing filename collisions (including omitted L in sweep/density) are deliberately refused, not renamed.

Before production: run full tests on both clusters (strict Anvil, portable Great Lakes), exact Anvil probe, isolated Row dry runs for all three actions, inspect account/partition/environment and directory expansion, fresh named environment creation, small Slurm smoke job, and verified persistent backups per data-preservation.md. No production submission or merge until gates pass. Keep existing environments intact. Row account propagation and product semantics require actual cluster verification.

## Final acceptance (2026-12-11)

See [release notes](release-v1.0.0.md) for observed results and explicitly accepted outstanding checks. The repository owner accepted Phase 8 and waived the production-data backup prerequisite for the GitHub merge; no backup or storage migration is claimed. The preservation guidance remains applicable to future data migrations.
