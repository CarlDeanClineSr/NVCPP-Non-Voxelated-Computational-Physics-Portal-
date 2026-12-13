import runner as run
import engine as e
import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np


class RunnerTests(unittest.TestCase):
    def test_prior_classifier(self):
        A,B = e.ref.scene(0,0)
        expected = e.ref.classify(A,B,6)
        stats,_,_,rows = e.classify(A,B,6,e.ref.ANGLES)
        self.assertEqual(len(rows),21)
        for d,old in zip(rows,expected):
            self.assertEqual((d['decision'],stats['candidate'],round(float(d['margin']),5),
                              round(float(d['gain']),5)),old[2:])

    def test_independent_angles_and_reordering(self):
        rows,seeds = run.config('pilot',151)
        A,C,B,*_ = e.render(rows,seeds[0])
        alt = e.render(rows[::-1],seeds[0])
        np.testing.assert_array_equal(A,alt[0])
        np.testing.assert_array_equal(B,alt[2][::-1])
        angles = [r['angle_deg'] for r in rows]
        noise=rows[0]['noise_e']
        a=e.classify(A,B,noise,angles)[-1]
        b=e.classify(A,B[:,::-1],noise,angles)[-1]
        self.assertEqual(a,[b[3*i+j] for i in range(11) for j in (2,1,0)])
        self.assertTrue(all(d['decision']=='uncertain' for d in a[:3]))

    def test_physics(self):
        for row in run.GRID[::11]:
            # Evaluate the kernel on the half-height contour, not nearest pixel.
            for angle in (0,.4,np.pi/2):
                xy=np.array([row['major']*np.cos(angle),row['minor']*np.sin(angle)])/2
                with patch.object(e,'X',np.array([0,xy[0]])),patch.object(e,'Y',np.array([0,xy[1]])):
                    k=e.profile(row,[0,0],0)
                    self.assertAlmostEqual(k[1]/k[0],.5)
        self.assertAlmostEqual(e.ref.rotate([1,0],90)[1],1)
        rows,seeds=run.config('pilot',0)
        _,data,_=e.field(rows,seeds[0])
        for d in data:
            self.assertAlmostEqual(d['R'],d['R_direction'])

    def test_control_and_blank(self):
        rows,seeds=run.config('controls',0)
        self.assertEqual(len(seeds),100)
        _,data,_=e.field(rows,64000001,True)
        self.assertEqual(data[0]['truth'],'primary_only')
        blank=np.full((27,27),1000.)
        self.assertEqual(e.classify(blank,[[blank]],6,[30])[-1][0]['decision'],'uncertain')

    def test_failed_fit_abstains(self):
        A,B=e.ref.scene(0,0)
        stats,pos,p,q=e.ref.compare(A,A,6)
        stats.update(ok=0,candidate=0)
        with patch.object(e.ref,'compare',return_value=(stats,pos,p,q)):
            self.assertTrue(all(d['decision']=='uncertain' for d in e.classify(A,B,6,e.ref.ANGLES)[-1]))

    def test_resume_and_corruption(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            run.execute(root,limit=1)
            f=next(root.glob('*.zip'))
            sha=run.digest(f)
            f.with_suffix('.json').unlink()
            f.write_bytes(b'incomplete')
            run.execute(root,limit=1)
            self.assertEqual(run.digest(f),sha)
            self.assertEqual(run.execute(root,limit=1)['blocks'],2)
            with self.assertRaises(ValueError):
                run.execute(root,mode='production',limit=1)
            f.write_bytes(b'bad')
            with self.assertRaises(ValueError):
                run.execute(root,limit=1)

    def test_invalid_keys(self):
        rows,seeds=run.config('pilot',5)
        meta,records,images=e.field(rows,seeds[0])
        for bad in (records[:-1],records[:-1]+records[:1]):
            with TemporaryDirectory() as tmp,patch.object(e,'field',return_value=(meta,bad,images)):
                with self.assertRaises(ValueError):
                    run.write_block((Path(tmp),'pilot',5))
                self.assertFalse(list(Path(tmp).glob('*.json')))

    def test_production_layout(self):
        self.assertEqual(len(run.CONTROL),12)
        self.assertEqual(sum(len(run.config('production',b)[1]) for b in range(324)),19440)
        control_seeds=set()
        for b in range(12):
            control_seeds.update(run.config('controls',b)[1])
        self.assertEqual(control_seeds,set(range(61000000,61001200)))
