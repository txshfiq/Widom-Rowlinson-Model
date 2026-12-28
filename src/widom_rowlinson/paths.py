"""Repository-relative paths. Importing this module never touches research data."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRANSITIONS = ROOT / "datasets" / "transitions"
DATA = ROOT / "data"
WORKSPACE = DATA / "workspace"
SAMPLING = DATA / "sampling"
RESULTS = DATA / "results"
FREE_ENERGY = DATA / "freeEnergy"
MOVIES = DATA / "movies"
SWEEPING = SAMPLING / "sweeping"


def require_data():
    """Reject a missing or broken data root without replacing it."""
    if not DATA.is_dir():
        raise FileNotFoundError(f"Data directory missing or inaccessible: {DATA}")
    return DATA
