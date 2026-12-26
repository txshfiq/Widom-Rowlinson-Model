import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from widom_rowlinson import reset


class FreshResetTests(unittest.TestCase):
    def test_density_reset_is_lattice_specific(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            other = root / "freeEnergy/square/M10/run_1.npz.wr-lock"
            other.mkdir(parents=True)
            other.with_suffix("").write_bytes(b"keep")
            target = root / "freeEnergy/triangular/M10/run_1.npz"
            target.parent.mkdir(parents=True)
            target.write_bytes(b"old")
            points = [dict(lat="triangular", M=10, L=42, run=1)]
            self.assertEqual(reset.reset_plan("densities", root, points), [target.parents[1]])
            lock = target.with_name(target.name + ".wr-lock")
            lock.mkdir()
            with self.assertRaisesRegex(RuntimeError, "--force-unlock"):
                reset.reset_plan("densities", root, points)
            with patch.dict(sys.modules, signac=object()), patch.object(reset, "assert_idle"), \
                    patch.object(reset, "initialize"):
                reset.fresh_initialize("densities", points, root, root, yes=True, force_unlock=True)
            self.assertTrue(other.is_dir())
            self.assertEqual(other.with_suffix("").read_bytes(), b"keep")
            self.assertFalse(target.exists())
            self.assertFalse(lock.exists())
            archive = next((root / ".wr-archive").iterdir()) / "data"
            self.assertEqual((archive / target.relative_to(root)).read_bytes(), b"old")
            self.assertTrue((archive / lock.relative_to(root)).is_dir())

    def test_other_lock_scopes(self):
        for action, folder, name in [
            ("run_simulation", "sampling", "run.npy"),
            ("sweep", "sampling/sweeping", "run.npy"),
            ("low_z_densities", "LowFugacity/square/M10", "z.txt"),
        ]:
            with self.subTest(action=action), TemporaryDirectory() as tmp:
                root = Path(tmp)
                lock = root / folder / (name + ".wr-lock")
                lock.mkdir(parents=True)
                with self.assertRaises(RuntimeError):
                    reset.reset_plan(action, root, [])
                plan = reset.reset_plan(action, root, [], force_unlock=True)
                self.assertEqual(plan, [lock.parent if action == "sweep" else lock])
