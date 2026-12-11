# Phase 3: active Python layout

Install in the existing environment using `python -m pip install -e . --no-deps --no-build-isolation` (or use PYTHONPATH pointing to src for validation without installation). Run Row from the repository root. Initializers now live under experiments/ and retain their original destructive behavior: do not run against production data during validation.

Compatibility imports remain at src/core.py, src/paths.py and src/lattice/{arch_lattices,lattice_display,lattice_movie}.py for legacy scripts. The original core_temp.py remains unchanged. Legacy C++ and historical data stay in place. Active notebook migration is a separate commit within Phase 3. No dependency upgrades, scientific changes or workflow resource changes are intended.

Run the 57 regression tests and compare the baseline probe byte-for-byte on Anvil before proceeding.
