# v1.0.1 initialization update 

Default CLI initialization replaces the active experiment by moving matching job directories, recognized outputs and logs into data/.wr-archive/<unique directory>. The data root and historical repository datasets are untouched. Other experiment schemas and their output directories remain active. Standard sampling recognizes the current crystal/demixed filename patterns; sweep and density archive their dedicated directories. Unknown files and movies remain; inspect them if notebooks consume them. Exclude .wr-archive from recursive analysis. Archives are not persistent backups and may consume storage.

--dry-run and --preview never write; --append retains old behavior; --yes skips the confirmation only. The Python initialize() API remains additive. Fresh mode checks the current user's entire Slurm queue twice and refuses stale output locks. It cannot detect other users, other clusters, direct processes or submissions racing the reset. Ensure exclusive access across all checkouts. Local .row is archived in full (including tracked cache files); this resets tracking for all actions, while other action completion markers remain. Do not restore stale .row from Git. Old outputs without markers may still require manual review. No automatic permanent deletion. Reset is not transactional: if interrupted, inspect the printed archive and active directories before retrying. The archive is on the same storage as data, not a backup. No scientific algorithms or grids changed.

Run targeted tests and an isolated live reset on each cluster before production use. Historical phase documentation describes the earlier additive default.

## Acceptance — 2026-12-13

Great Lakes: 19 targeted tests passed, one NumPy conversion warning. Disposable CLI validation confirmed 1500 active statepoints after repeated reset, archival of the dummy sampling file, and preservation of the sweep directory. Preview piped to head emitted a benign BrokenPipeError; use less instead. Post-reset Row submission and Anvil validation remain outstanding; user accepted deployment with Anvil validation deferred. Before production submission, preview Row scripts and verify the intended data root. No production data was modified by the validation.

## Submission default follow-up

Omitting --limit now leaves Row's native all-eligible behavior intact. Explicit positive limits still cap jobs; --execute remains required for real submissions. This is not a concurrency limit. New mocked command-construction tests cover both execution modes and invalid limits; cluster execution has not yet been validated for this follow-up.
