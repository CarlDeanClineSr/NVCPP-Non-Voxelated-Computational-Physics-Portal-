"""Build and check the planned trial schedule only. No images or scores."""
from itertools import product
import csv
import math


def schedule():
    factors = product((3, 5, 8), (2.6, 3.3, 4.0), (4000, 8000), (3, 8, 12),
                      (6, 12), ((3, 1), (3, .75), (1.9, 1)))
    for block, (r, width, flux, ratio, noise, shape) in enumerate(factors):
        beta, q = shape
        angles = [('fixed_angle', x, None) for x in (0, 5, 10, 15, 30, 45, 90)]
        for target in (.25, .50, .75, 1.0):
            angle = math.degrees(2*math.asin(width*target/(2*r)))
            angles.append(('matched_R', angle, target))
        for j, (arm, angle, target) in enumerate(angles):
            d = 2*r*math.sin(math.radians(angle)/2)
            assert 0 <= angle <= 90 and (target is None or
                math.isclose(d/width, target, abs_tol=1e-12))
            yield dict(block=block, arm=arm, slot=j, radius=r, fwhm=width,
                       major=width/math.sqrt(q), minor=width*math.sqrt(q),
                       beta=beta, primary_e=flux, ratio=ratio, noise_e=noise,
                       angle_deg=angle, displacement_px=d, R=d/width,
                       target=target, seed_start=60000000+block*1000,
                       repeats=60, fold=(block//108 + block//36 + block%3)%3)


if __name__ == '__main__':
    rows = list(schedule())
    assert len(rows)==324*11
    assert len({(t['block'], t['slot']) for t in rows})==len(rows)
    for k in range(324):
        group=rows[k*11:(k+1)*11]
        assert len({round(t['angle_deg'],9) for t in group})==11
    with open('schedule.csv','w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows),'schedule rows;',len(rows)*60*3,'classification slots')
