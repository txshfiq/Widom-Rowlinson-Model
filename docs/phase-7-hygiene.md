# Phase 7: repository hygiene

The root README documents the active package, historical materials, installation, initialization, HPC workflow and validation. Ignore rules cover external data, generated Python files, scheduler state, local editor settings and logs. workflow.toml is deliberately tracked.

Tracked Python bytecode is removed from the current tree (recoverable from the preceding commit). The original historical include directory, including its metadata file, remains byte-identical. No scientific dataset, notebook, figure, binary, source or regression fixture is removed. Obsolete workflow-only entry symlinks src/actions/project.py and src/test.py are removed; the legacy targets remain. C++ build and adjacency aliases, historical density alias and compatibility imports remain because archived code uses old paths or imports. Legacy execution is not certified.

The tracked .row files and editor settings are retained pending verified local backups; ignore rules alone do not untrack them. Do not switch production checkouts to a cleanup commit until local state is backed up. Phase 8 must verify Row submission syntax, scheduler account propagation, output collision handling, environment creation and both clusters. No production storage was accessed.
