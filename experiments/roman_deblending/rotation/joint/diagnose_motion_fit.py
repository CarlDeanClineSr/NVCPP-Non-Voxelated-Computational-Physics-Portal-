"""Replay the sole pilot solver timeout in memory. Never updates the accepted records."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

import motion_runner as r
from motion_runner import np, v, p


def diagnostic(folder):
    prefix = folder/'005_steep_mid'
    _, digest, _ = json.loads(prefix.with_suffix('.done').read_bytes())
    record = p.read(prefix.with_suffix('.fit'), digest)
    case = record['cases']['bright_narrow']
    info, _, frame = r.scene(5,'steep','mid')
    images = [frame('bright_narrow',i)[0] for i in range(3)]
    r.require(p.digest(np.stack(images).tobytes()) == case['pixels'], 'wrong images')
    solver = v.least_squares
    output = []
    for limit in (120,480):
        def experiment(*args, **kwargs):
            kwargs['max_nfev'] = limit
            return solver(*args, **kwargs)
        with patch.object(v,'least_squares',experiment):
            refit = v.abc(*images,info['angle'],info['noise'],np.array(record['center']['q']),
                          record['starts'][case['start']])
        if limit == 120:
            r.require(refit == case['fit'], 'original solver record differs')
        model = refit['fits']['fixed']
        d = v.old.assess(refit,frame('bright_narrow',3)[0],90,info['noise'])
        calls = {key:0 for key in r.j.RULES}
        for row in r.schedule():
            if (row['regime'],row['site'],row['kind']) != ('steep','mid','bright_narrow'):
                continue
            shift=r.det.shift(4,row['direction'])
            q=record['grid']['4_'+row['direction']]['q']
            obs=frame('bright_narrow',4,shift,row['fraction'])[0]
            result=r.j.confirm(refit,d,obs,shift,np.array(q),info['noise'])
            for key in calls:
                calls[key]+=result[key]
        output.append(dict(limit=limit, fixed_evaluations=model['calls'],
                           D_scores=d, artifactual_calls_by_rule=calls,
                           converged=model['ok'], fixed_BIC=model['bic'],
                           proposed=refit['proposed'], template=refit['template']))
    return output


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(json.dumps(diagnostic(parser.parse_args().folder),indent=2))
