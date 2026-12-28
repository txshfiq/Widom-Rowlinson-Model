import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from transition_sync import HEADER, points, sync_lattice


class TransitionSyncTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "transitions.csv"
        self.path.write_text(",".join(HEADER) + "\n30,4.2,0.01,C -> D")
        self.rows = []
        self.tab = Mock(title="triangular")
        self.tab.get.side_effect = lambda *a, **kw: self.rows[:]
        self.tab.update.side_effect = lambda **kw: self.rows.extend(kw["values"])
        self.tab.append_rows.side_effect = lambda rows, **kw: self.rows.extend(rows)

    def test_fresh_clone(self):
        path = self.path.parent / "triangular" / "transitions.csv"
        self.rows.extend([HEADER, [30, 4.2, 0.01, "C -> D"]])
        sync_lattice(path, self.tab)
        sync_lattice(path, self.tab)
        with path.open() as stream:
            self.assertEqual(points(list(csv.reader(stream))), points(self.rows))
        self.tab.append_rows.assert_not_called()

    def test_empty_gspread_range(self):
        self.tab.get.side_effect = lambda *a, **kw: self.rows[:] or [[]]
        sync_lattice(self.path, self.tab)
        self.assertEqual(self.rows, [HEADER, [30, 4.2, 0.01, "C -> D"]])

    def test_missing_remote_header_with_data(self):
        self.rows.extend([[], [30, 7, 0.01, "C -> D"]])
        with self.assertRaisesRegex(ValueError, "Google Sheets tab 'triangular': Expected header"):
            sync_lattice(self.path, self.tab)
        self.tab.update.assert_not_called()
        self.tab.append_rows.assert_not_called()

    def test_two_clusters(self):
        sync_lattice(self.path, self.tab)
        other = self.path.with_name("other.csv")
        other.write_text(",".join(HEADER) + "\n40,5.1,0.02,C -> D\n")
        sync_lattice(other, self.tab)
        sync_lattice(self.path, self.tab)
        sync_lattice(self.path, self.tab)
        for path in (self.path, other):
            with path.open() as stream:
                self.assertEqual(points(list(csv.reader(stream))), points(self.rows))
        self.assertEqual(len(self.rows), 3)

    def test_conflict(self):
        self.rows.extend([HEADER, [30, 7, 0.01, "C -> D"]])
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "Different estimates"):
            sync_lattice(self.path, self.tab)
        self.assertEqual(self.path.read_bytes(), before)
        self.tab.append_rows.assert_not_called()
        self.tab.update.assert_not_called()
