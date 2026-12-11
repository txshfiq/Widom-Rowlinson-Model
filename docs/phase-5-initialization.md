# Phase 5: additive experiment initialization

The three active initializers retain the original statepoint grids and loop order: simulation 1500, density 100, sweep 2400. Importing them does not initialize a project. Running them creates missing jobs only; existing jobs, documents and output files are retained. There is no reset/delete option.

Use the installed package or PYTHONPATH=src. For example, python experiments/init.py --dry-run counts requested statepoints without writing files. By default the existing repository data directory is required; --data-root allows an explicit existing isolated directory. Missing and broken roots are rejected, not created or replaced. Dry run reports requested count, not the number of new jobs.

Different experiment schemas can coexist after additive initialization. Do not submit unfiltered Row actions to a mixed workspace; use dedicated workspaces or appropriate selection. Shared workflow changes are deferred to Phase 6. Do not run initialization concurrently with other workspace writers. This is not a transactional batch operation: interrupted runs may leave some newly initialized jobs, and can be repeated. No production backup is implied. Historical initializers under legacy remain unsafe and must not be used against production data.

Tests exercise original grids, dry run, missing roots, real Signac job preservation and repeatability with directory and symlink roots. Run with the workflow dependency installed.
