"""Merge local transition CSVs with Google Sheets without clearing remote data."""

import csv
import fcntl
import io
import math
import os
from pathlib import Path

from widom_rowlinson.paths import TRANSITIONS

HEADER = ["M", "z_crit", "z_crit_err", "transition_type"]
LATTICES = (
    "SHD", "bathroom", "hexagonal", "kagome", "leaf", "ruby",
    "snub", "square", "star", "trellis", "triangular",
)


def points(rows):
    """Validate a table and index it by the same key as transition_processor."""
    if not rows or rows[0] != HEADER:
        raise ValueError(f"Expected header {HEADER}")
    result = {}
    for row in rows[1:]:
        if not row:
            continue
        m, z, err, kind = row
        m = int(str(m))
        if m < 1 or kind not in ("G -> D", "G -> C", "C -> D"):
            raise ValueError(f"Invalid transition: {row}")
        if not all(math.isfinite(float(x)) and float(x) >= 0 for x in (z, err)):
            raise ValueError(f"Invalid estimate: {row}")
        key = (m, kind)
        if key in result:
            raise ValueError(f"Duplicate (M, transition_type)={key}; check the table before syncing")
        result[key] = [m, float(z), float(err), kind]
    return result


def read_remote(tab):
    rows = tab.get("A:D", value_render_option="UNFORMATTED_VALUE")
    # gspread returns [[]] for an empty range.
    if not rows or rows == [[]]:
        return None
    try:
        return points(rows)
    except ValueError as exc:
        raise ValueError(f"Google Sheets tab {tab.title!r}: {exc}") from exc


def sync_lattice(path, tab):
    # Use the same file lock as transition_processor, including during upload.
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+", newline="", encoding="utf-8") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.seek(0)
        content = stream.read()
        if not content:
            csv.writer(stream).writerow(HEADER)
            stream.seek(0)
            content = stream.read()
        local = points(list(csv.reader(io.StringIO(content))))
        remote = read_remote(tab)
        if remote is None:
            tab.update(range_name="A1:D1", values=[HEADER])
            remote = {}

        missing = sorted(local.keys() - remote.keys())
        if missing:
            tab.append_rows([local[key] for key in missing], table_range="A:D",
                            value_input_option="RAW", insert_data_option="INSERT_ROWS")
            # Include concurrent appends and detect duplicate keys after a race.
            remote = read_remote(tab)
            if remote is None or not local.keys() <= remote.keys():
                raise ValueError("Upload not confirmed; rerun sync")

        incoming = sorted(remote.keys() - local.keys())
        if incoming:
            stream.seek(0, os.SEEK_END)
            if not content.endswith(("\r", "\n")):
                stream.write("\n")
            csv.writer(stream).writerows(remote[key] for key in incoming)

        print(f"{tab.title}: uploaded {len(missing)}, downloaded {len(incoming)}")
        # Sheets rounds numeric cells to about 15 significant digits.
        conflicts = []
        for key in sorted(local.keys() & remote.keys()):
            _, z, err, _ = local[key]
            _, other_z, other_err, _ = remote[key]
            if (not math.isclose(z, other_z, rel_tol=1e-14)
                    or not math.isclose(err, other_err, rel_tol=1e-14)):
                conflicts.append(key)
        if conflicts:
            raise ValueError(f"Different estimates for (M, transition_type)={conflicts}; both versions kept")


def main():
    import gspread

    paths = sorted(set(TRANSITIONS.glob("*/*.csv")) | {
        TRANSITIONS / name / "transitions.csv" for name in LATTICES
    })
    credentials = os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or Path(__file__).with_name(
        "transition-data.json"
    )
    client = gspread.service_account(filename=str(credentials))
    sheet_id = os.getenv("TRANSITION_SHEET_ID")
    book = client.open_by_key(sheet_id) if sheet_id else client.open("Transition Data")
    tabs = {tab.title: tab for tab in book.worksheets()}
    errors = []
    for path in paths:
        name = path.parent.name
        try:
            if name not in tabs:
                tabs[name] = book.add_worksheet(title=name, rows=1000, cols=len(HEADER))
            sync_lattice(path, tabs[name])
        except (ValueError, OSError, csv.Error, gspread.exceptions.APIError) as exc:
            errors.append(f"{path}: {exc}")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
