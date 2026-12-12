# v1.0.0 — Project architecture refactor

Accepted 2026-12-11. Scientific validation revision: `e95659a56bac88e3858763d6c86ac11183ff986a`. This release adds documentation only to that tested revision.

## Changes

- Centralized data paths and active Python package; separate simulations, experiment initialization, analysis and visualization.
- Preserved legacy implementations, historical datasets, original binaries and reference fixtures.
- Additive Signac initialization; shared Row workflow, schema-aware dispatch, guarded output and completion records.
- Portable environment specification and cluster-specific setup guides.

## Validation

75 tests passed on each cluster in both existing and fresh environments (300 test executions). Anvil strict baseline matched exactly; Great Lakes portable mode permits only demixed absolute error <= 1e-15. Both clusters passed isolated dry runs for all three actions. Great Lakes live simulation completed 10,000 steps with a five-minute limit, exit code 0:0, finite three-element output, completion record and no eligible resubmission. Independent checksum comparison was not reported. Anvil live smoke completion remains unconfirmed at acceptance. Sweep and density actions were not tested in live scheduler jobs.

## Migration and limitations

Both production data roots are symlinks. Keep existing wr_lattice environments. Before changing a local checkout, check scheduler jobs, local modifications and tracked Row state; preserve private configuration and do not replace data symlinks. The owner waived the production-data backup prerequisite for the GitHub merge; no backup or local migration is claimed. Historical preservation guidance remains in docs/data-preservation.md.

Use the guarded Python submission wrapper, not unfiltered Row submission. Row's native status may show unrelated schemas as eligible. Refresh PYTHONPATH after changing directories and verify paths.ROOT matches the current checkout; stale imports can redirect submission. Automatic root mismatch rejection is deferred, as are native Row eligibility filters. Existing outputs, markers and stale locks require manual review. Direct CLI and legacy writers bypass guards. Keep the original archive branch and pre-refactoring tag, and retain the refactoring branch.
