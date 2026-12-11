# Phase 2: filesystem paths

Active Python entry points retain their existing locations and output names. The shared src/paths.py anchors data paths to the checkout, not the working directory. It does not create or replace the data root; an existing directory or symlink is accepted, and a missing or broken root raises an error.

Initializers and movie cleanup still contain their original destructive operations. Do not run them against production data during validation. Non-destructive initialization is a later phase. No legacy C++ drivers, obsolete analysis scripts, notebooks, workflow configuration or dependency manifests are migrated in this commit. Run Row from the repository root until workflow migration. Notebook paths will be migrated with notebook organization.

Validate in the isolated Anvil checkout using the original environment, PYTHONHASHSEED=0, MPLBACKEND=Agg and PYTHONDONTWRITEBYTECODE=1. Run the full pytest suite, then compare a new baseline probe with the tracked reference. No production data link or HPC submission is needed.
