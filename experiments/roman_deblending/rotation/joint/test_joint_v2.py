"""Decision gates, old adversarial examples, isolation, paired inputs and recovery."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_v2 as run
import development as old
import joint_v2 as j
import numpy as np


def table(single, fixed, sky, mixed):
    fits = {name: dict(bic=value, ok=True, boundary=[], p=[1000,.3,.3,0,500,0,0,5,0,50,40])
            for name, value in zip(j.v1.NAMES, [single, fixed, sky, mixed])}
    return dict(fits=fits)


class TestJointV2(unittest.TestCase):
    def test_two_distinct_questions(self):
        q = j.decide(table(50, 40, 0, 1), 30)
        self.assertEqual((q['sky']['status'], q['artifact']['status']), ('yes', 'uncertain'))
        q = j.decide(table(50, 0, 40, 1), 30)
        self.assertEqual((q['sky']['status'], q['artifact']['status']), ('uncertain', 'yes'))
        q = j.decide(table(100, 20, 30, 0), 30)
        self.assertEqual((q['sky']['status'], q['artifact']['status']), ('yes', 'yes'))

    def test_strict_gates(self):
        for values in [(10, 20, 0, 2), (30, 6, 0, 2), (15, 0, 10, 1)]:
            self.assertNotEqual(j.decide(table(*values), 25)['sky']['status'], 'yes')
        fits = table(50, 40, 0, 1)
        self.assertEqual(j.decide(fits, 0)['reason'], 'no_rotation')
        best = fits['fits']['sky']
        best['p'][9] = 600
        self.assertEqual(j.decide(fits, 25)['reason'], 'primary_ambiguous')
        best['boundary'] = [9]
        self.assertEqual(j.decide(fits, 25)['reason'], 'boundary')
        fits['fits']['fixed']['ok'] = False
        self.assertEqual(j.decide(fits, 25)['reason'], 'optimizer_failure')
        best['bic'] = np.nan
        with self.assertRaises(ValueError):
            j.decide(fits, 25)

    def test_dual_confirmation(self):
        p = np.array([1000,.32,.32,0,500,0.,0.,5.,0.,140.])
        A, B, C = [j.v1.image(p, 'sky', a) for a in (0, 40, -30)]
        blob, sha = j.seal(A, B, 40)
        record = json.loads(blob)
        self.assertEqual(record['v1'].encode(), j.v1.seal(A, B, 40)[0])
        self.assertTrue(j.confirm(blob, sha, C)['confirmed'])
        self.assertFalse(j.confirm(blob, sha, j.v1.image(p[:7], 'single', -30))['confirmed'])
        with self.assertRaises(ValueError):
            j.confirm(blob + b' ', sha, C)
        with self.assertRaises(ValueError):
            j.confirm(blob, sha, np.full_like(C, np.nan))
        with self.assertRaises(ValueError):
            j.seal(A, B, 40, repeat_angle=np.inf)

    def test_either_veto_and_equal_threshold(self):
        # Unit test each comparator in isolation with constant, exactly specified gains.
        raw, sha = j._pack(dict(joint=dict(choice='uncertain', fits=table(60,30,0,2)['fits']),
                                 null='fixed', noise=0))
        q = j.decide(table(60,30,0,2), 30)
        blob, digest = j._pack(dict(v1=raw.decode(), v1_sha=sha, repeat_angle=-30, v2=q))
        for fail in j.NULLS:
            def prediction(p, name, angle):
                arr = np.full((27,27), 1000.)
                if name == fail:
                    arr.flat[:10] -= 10
                elif name in j.NULLS:
                    arr.flat[:11] -= 10
                return arr
            with patch.object(j.v1, 'confirm', return_value={'joint':('uncertain', None)}), \
                 patch.object(j.v1, 'image', side_effect=prediction):
                result = j.confirm(blob, digest, np.full((27,27), 1000.))
                self.assertFalse(result['confirmed'])
                self.assertEqual(result['veto'], [fail])
                self.assertEqual(result['gains'][fail], 10.)

    def test_old_examples_outside_fresh_counts(self):
        for i in (64, 132):
            _, a, n, _, frame, _ = old.scene(i)
            blob, sha = j.seal(frame(0), frame(1), a, n)
            result = j.confirm(blob, sha, frame(2))
            self.assertEqual(result['v1_label'], 'uncertain')
            self.assertEqual(result['confirmed'], i == 132)
            if i == 64:
                # V1 already abstained at its original threshold. Force only for regression.
                outer = json.loads(blob)
                self.assertEqual(outer['v2']['sky']['status'], 'uncertain')
                outer['v2']['sky']['status'] = 'yes'
                forced = j.confirm(*j._pack(outer), frame(2))
                self.assertEqual(forced['veto'], ['single'])

    def test_grid_and_resume(self):
        self.assertEqual(run.N, 1944)
        self.assertEqual(sum(len(run.modes(i)) for i in range(run.N)), 3402)
        with self.assertRaises(ValueError):
            run.scene(run.N)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            rows = run.process((folder, 0))
            self.assertEqual(len(rows), 4)
            self.assertEqual(len({(r['ab'], r['c']) for r in rows}), 1)
            self.assertEqual(rows, run.process((folder, 0)))
            (folder/'0000'/'rows.sha256').unlink()
            self.assertEqual(rows, run.process((folder, 0)))
            (folder/'0000'/'free.ab').write_bytes(b'corrupt')
            with self.assertRaises(ValueError):
                run.process((folder, 0))
