"""Failure accounting and replay regression tests on disposable pilot inputs."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import replay_full_motion as m
from replay_full_motion import r, p


class ReplayTests(unittest.TestCase):
    def test_inclusion(self):
        row = dict.fromkeys(m.SCORES,0.)
        row.update(proposed=1,base=0,D_pass=0,kind='jitter')
        flags = dict.fromkeys(m.FLAGS,0)
        flags['sky_status']='yes'
        self.assertEqual(m.reason(row,flags),'')
        self.assertEqual(m.outcome(row,flags,'base'),'D_rejected')
        for k in m.SCORES:
            for invalid in ('','nan',None,'-inf'):
                self.assertEqual(m.reason(dict(row,**{k:invalid}),flags),'invalid_score')
        for k in ('failed_ab','failed_abc','exhausted_ab','exhausted_abc'):
            self.assertEqual(m.reason(row,dict(flags,**{k:1})),k)
        for status in ('uncertain','no'):
            z,f = dict(row,proposed=0),dict(flags,sky_status=status)
            self.assertEqual(m.reason(z,f),status)
            self.assertEqual(m.outcome(z,f,'base'),status)
            self.assertEqual(m.outcome(z,dict(f,fit_failed=1),'T'),'numerical_failure')

    def test_localization_and_veto(self):
        row = dict.fromkeys(m.SCORES,11.)
        row.update(proposed=1,base=1,T=0,D_pass=1,kind='positive',error=1.)
        flags = dict(fit_failed=0)
        self.assertEqual(m.outcome(row,flags,'T'),'veto')
        self.assertEqual(m.outcome(row,flags,'base'),'recovered')
        self.assertEqual(m.outcome(dict(row,error=1.01),flags,'base'),'mislocalized_call')
        self.assertEqual(m.outcome(dict(row,kind='persistent'),flags,'base'),'false_call')

    def test_disposable_timeout(self):
        meta,truth,frame = r.scene(5,'steep','mid')
        kind = 'bright_narrow'
        stars = r.cal.stars(meta['seed'],meta['noise'],truth)
        blocks = [b for b in r.schedule() if (b['regime'],b['site'],b['kind'])==('steep','mid',kind)]
        fit = r.build_fit(meta,frame,stars,blocks,p.digest(p.pack(stars)))
        original = p.pack(fit)
        retry = m.refit(fit,[kind],stars,meta,frame)
        self.assertEqual(p.pack(fit),original)
        self.assertEqual(retry['retried_ab'],[])
        primary,secondary = [list(r.scores(obj,p.digest(p.pack(obj)),meta,truth,frame,blocks))
                             for obj in (fit,retry)]
        self.assertEqual(len(primary),56)
        for a,b in zip(primary,secondary):
            self.assertEqual((a['D_hash'],a['E_hash']),(b['D_hash'],b['E_hash']))
        self.assertEqual(sum(z['T'] for z in primary),0)
        self.assertEqual(sum(z['T'] for z in secondary),26)
        self.assertEqual(m.flags(fit,kind,120)['failed_abc'],1)
        self.assertEqual(m.flags(retry,kind,480)['failed_abc'],0)
        self.assertEqual(retry['cases'][kind]['fit']['fits']['fixed']['calls'],242)
        fit['cases'][kind]['pixels']='corrupt'
        with self.assertRaises(ValueError):
            m.refit(fit,[kind],stars,meta,frame)


if __name__=='__main__':
    unittest.main()
