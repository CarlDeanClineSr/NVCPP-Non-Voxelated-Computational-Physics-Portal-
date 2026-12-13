"""Regression checks for the nine-step disposable sweep."""
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fine_v24 as f
from summarize_fine import gates
from verify_fine import verify_one


class FineTests(unittest.TestCase):
    def test_denominators(self):
        kinds = Counter(k for i in range(f.N) for k in f.kinds(i))
        self.assertEqual(kinds, dict(sky=54, mixed=54, stress=36, aligned=108,
                                     independent=108, persistent=108, mismatch=108))
        self.assertEqual({f.scene(i, f.kinds(i)[0])[0]['seed'] for i in range(f.N)},
                         set(range(137240000, 137240252)))
        for i in [-1, 252]:
            with self.assertRaises(ValueError):
                f.kinds(i)
        with self.assertRaises(ValueError):
            f.scene(0, 'aligned')

    def test_distances(self):
        self.assertEqual(len(f.SHIFTS), 72)
        self.assertEqual(len({(d, dr) for d, dr, x in f.SHIFTS}), 72)
        self.assertEqual(f.DISTANCES, tuple(np.arange(2, 4.01, 0.25)))
        for d, dr, x in f.SHIFTS:
            self.assertAlmostEqual(np.linalg.norm(x), d)
            np.testing.assert_allclose(f.cal.weights('bilinear', x) @ f.cal.SITES, x, atol=1e-12)
        for method in f.METHODS:
            np.testing.assert_equal(f.cal.weights(method, f.p.ZERO), f.cal.weights('local', f.p.ZERO))

    def test_gates(self):
        self.assertTrue(gates(674, 40, 8, 8))
        self.assertFalse(gates(673, 40, 8, 8))
        self.assertFalse(gates(674, 41, 8, 8))
        self.assertFalse(gates(674, 40, 9, 8))
        self.assertTrue(gates(85, 5, 1, 1))
        self.assertFalse(gates(84, 5, 1, 1))

    def test_control_pairing(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            f.generate(d, 108)
            counts = verify_one((d, 108))
            self.assertEqual(counts['rows'], 576)
            self.assertEqual(counts['fit'], 24)
