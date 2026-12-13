"""Check the normalized-displacement design without simulating any observations."""
from collections import Counter
from math import isclose, comb
from schedule import schedule


def check():
    grid = list(schedule())
    starts = [r for r in grid if r['slot'] == 0]
    assert len(grid) == 3564 and len(starts) == 324
    assert Counter(t['fold'] for t in starts) == {0:108, 1:108, 2:108}
    keys = ('radius', 'fwhm', 'primary_e', 'ratio', 'noise_e', 'beta', 'major', 'minor')
    assert len({tuple(t[k] for k in keys) for t in starts}) == 324
    for t in starts:
        rows = [x for x in grid if x['block'] == t['block']]
        assert sorted(x['slot'] for x in rows) == list(range(11))
        assert all(x['fold'] == t['fold'] and x['seed_start'] == t['seed_start']
                   and x['repeats'] == 60 for x in rows)
        assert len({round(x['angle_deg'],9) for x in rows}) == 11
        assert {x['angle_deg'] for x in rows if x['arm']=='fixed_angle'} == {0,5,10,15,30,45,90}
        assert {x['target'] for x in rows if x['arm']=='matched_R'} == {.25,.5,.75,1}
        assert isclose(t['major']*t['minor'],t['fwhm']**2)
    seeds = {t['seed_start']+j for t in starts for j in range(60)}
    assert len(seeds)==19440
    controls = set(range(61000000,61001200))
    pilot = set(range(62000000,62000324))
    assert len(seeds | controls | pilot)==19440+1200+324
    counts = Counter()
    for t in grid:
        counts[t['arm'] if t['angle_deg'] else 'zero'] += 3*t['repeats']
    assert counts == {'zero':58320,'fixed_angle':349920,'matched_R':233280}
    print('Decisions', dict(counts), 'total',sum(counts.values()))
    print('Fields',len(seeds),'blocks per fold',dict(Counter(t['fold'] for t in starts)))
    print('Matched contrasts',4*sum(comb(n,2) for n in (3,3,2,3,2,3)))


if __name__ == '__main__':
    check()
