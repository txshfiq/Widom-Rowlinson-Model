# Data preservation gate

Phase 1 is additive only. Do not run original initializers: they delete workspace subdirectories and result files; production and sweep initializers also delete sampling files. Do not submit jobs or run movie generation against production storage.

Before any migration on each cluster:
- Check git status, revision and scheduler queue (squeue -u "$USER"). Stop if jobs are active.
- Preserve local workflow.toml, uncommitted source changes, .row state and environment inventories privately. Do not publish allocation identifiers or local paths in new documentation.
- Inspect data with ls -ld data and readlink -f data. Anvil uses a scratch symlink; Great Lakes uses a normal directory. Never replace either.
- Back up the actual data target to approved persistent storage, including Signac metadata, workspace, sampling, results, freeEnergy and movies. A scratch archive alone is not a backup. Verify counts, sizes and checksums; retain the original until restoration is verified. No backup is claimed by this commit.
- Use an isolated checkout and disposable data directory for all tests. Never point test data at production.
- Preserve 121 historical NPZ files, 73 adjacency lists, notebook outputs, figures, vendored headers and original binaries. Compare original Git blob IDs with the baseline manifest after moves; use raw checksums for external files.
- Do not use git clean -fdx, force push, destructive reset or history rewriting. Never untrack generated state until its local backup is verified.

The existing output formats and filenames remain unchanged. Future initialization must reject incompatible workspaces, guard output collisions and require explicit authorization for cleanup. Completion records must be tied to validated scientific outputs. No implementation of these changes is included in Phase 1.

Review gate: confirm baseline tests and repeatability, verify backups and approve Phase 2 separately. No scheduler submissions or production data changes are authorized.
