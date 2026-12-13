"""Pilot-only regression tests, including checksum and interrupted-block recovery."""
from pathlib import Path
import sys
import tempfile
import unittest
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parent))
import motion_runner as m
import numpy as np

class MotionTests(unittest.TestCase):
    def test_inventory(self):
        data=m.schedule()
        self.assertEqual(Counter(r['arm'] for r in data),dict(primary=3648,offset=288))
        self.assertEqual(len(data)*len(m.PILOT)*len(m.j.RULES),377856)
        self.assertEqual(sum(r['fields'] for r in data),425088)
        seeds={m.identity(i,False)[0] for i in range(12)}
        self.assertEqual(seeds,set(range(150269000,150269012)))
        self.assertTrue(seeds.isdisjoint(m.identity(i,True)[0] for i in range(216)))
        for i in (-1,12,216):
            with self.assertRaises(ValueError):
                m.scene(i,'flat','center')
        for j in range(6):
            counts=Counter(m.v.GRID[i][j] for i in m.PILOT)
            self.assertEqual(len(set(counts.values())),1)
        self.assertEqual(sum(i.bit_count()%2 for i in m.PILOT),6)

    def test_refuse_modified_schedule(self):
        original=m.SCHEDULE.read_bytes()
        with tempfile.TemporaryDirectory() as root:
            temp=Path(root)/'copy.csv'
            for raw in (original[:-50],original+original.splitlines()[-1],
                        original.replace(b'0.375',b'0.376'),original.replace(b'corner',b'center'),
                        original.replace(b'150260108',b'150260109')):
                temp.write_bytes(raw)
                with self.assertRaises(ValueError):
                    m.schedule(temp)

    def test_offsets(self):
        info,_,frame=m.scene(1,'steep','corner')
        for k in (2,3,4):
            alpha=np.radians({2:-30,3:90,4:-90}[k])
            r=info['offset']
            def turn(t):
                return np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])@r
            _,a=frame('partial_roll',k)
            _,b=frame('jitter',k)
            np.testing.assert_allclose(a['loc']-b['loc'],turn(.75*alpha)-turn(alpha))
            self.assertAlmostEqual(np.linalg.norm(b['loc']-b['sky']),.3)
        for direction in m.plan.DIRECTIONS:
            for shift,fraction,other in [(2,0,.5),(2,.25,.625),(2,.5,.75)]:
                a=frame('jitter',4,m.det.shift(shift,direction),fraction)[1]
                b=frame('jitter',4,m.det.shift(4,direction),other)[1]
                np.testing.assert_allclose(a['loc']-a['sky'],b['loc']-b['sky'],atol=1e-12)
        with self.assertRaises(ValueError):
            frame('jitter',3,m.det.shift(2,'S'))
        with self.assertRaises(ValueError):
            frame('jitter',4,m.det.shift(4,'W'),.3)

    def test_shape_and_flux(self):
        def widths(q):
            a,b,h,beta=q
            s=np.linalg.svd([[a,h],[0,b]],compute_uv=False)
            return 2*np.sqrt(2**(1/beta)-1)/s[::-1]
        for regime in m.plan.REGIMES:
            for site in m.plan.SITES:
                info,truth,frame=m.scene(2,regime,site)
                expected=widths(truth(info['origin']))
                images=set()
                for kind,scale,factor in [('elongated',[1.4,1/1.4],1),
                     ('bright_narrow',.8,1.5),('faint_wide',1.2,.5),
                     ('jitter',1,1),('partial_roll',1,1)]:
                    im,aux=frame(kind,4,m.det.shift(4,'NE'),.375)
                    images.add(im.tobytes())
                    np.testing.assert_allclose(widths(aux['q']),expected*scale)
                    self.assertAlmostEqual(aux['flux'],factor*info['flux']/info['ratio'])
                    self.assertAlmostEqual(m.det.profile(aux['loc'],aux['q']).sum(),1)
                self.assertEqual(len(images),5)

    def test_grid_and_gradients(self):
        for regime,scale in m.plan.REGIMES.items():
            meta,truth,_=m.scene(3,regime,'edge')
            for point in [(15,8),(-16,13),(11,-10),(0,0)]:
                q=truth(point)
                self.assertAlmostEqual(q[3],meta['beta']+scale*(2*point[0]-point[1])*.13/16)
                weights=m.cal.weights('bilinear',point)
                self.assertTrue(np.all(weights>=0))
                np.testing.assert_allclose(weights@m.cal.SITES,point,atol=1.e-12)
            with self.assertRaises(ValueError):
                m.cal.weights('bilinear',(16.1,0))

    def test_restart_and_corruption(self):
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root)
            sha=m.calibration((folder,0,'regional',False))
            blocks=[r for r in m.schedule() if r['site']=='center' and
                    r['regime']=='regional' and r['direction']=='E']
            args=(folder,0,'regional','center',blocks,sha,False)
            prefix=m.chunk(args)
            marker=folder/(prefix+'.done')
            first=marker.read_bytes()
            marker.unlink()
            m.chunk(args)
            self.assertEqual(first,marker.read_bytes())
            self.assertEqual(m.chunk(args),prefix)
            (folder/(prefix+'.fit')).write_bytes(b'broken')
            with self.assertRaises(ValueError):
                m.chunk(args)
