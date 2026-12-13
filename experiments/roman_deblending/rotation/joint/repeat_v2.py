"""Post hoc C-noise diagnostic. Keep all fitted A+B parameters fixed."""
import argparse
import csv
import json
from pathlib import Path
import compare_v2 as run
import numpy as np


def repeat(row, folder, remove_transient=False):
    i, mode = int(row['id']), row['mode']
    packed = (folder/f'{i:04}'/(mode+'.ab')).read_bytes()
    record = run.v2._check(packed, row['sha'])
    old = run.v2._check(record['v1'].encode(), record['v1_sha'])
    fits = old['joint']['fits']
    info, _, _ = run.scene(i)
    # Reconstruct the expected C image from the logged per-field inputs.
    center = np.array([info['x'], info['y']])
    offset = np.array([info['dx'], info['dy']])
    beta = info['beta']
    scale = np.array([info['major'], info['minor']])/(2*np.sqrt(2**(1/beta)-1))

    def profile(loc):
        xy = np.stack([run.v1.ref.X-loc[0], run.v1.ref.Y-loc[1]]).reshape(2,-1)
        uv = run.v1.rot(-info['theta']) @ xy / scale[:, None]
        psf = (1+(uv**2).sum(axis=0))**(-beta)
        return psf.reshape(27,27)/psf.sum()

    group = info['group']
    signal = profile(center)*(0 if group == 'blank' else info['flux'])
    if group in ('sky','mixed'):
        signal += info['flux']/info['ratio']*profile(center+run.v1.rot(-30) @ offset)
    if group in ('fixed','mixed','transient_C'):
        signal += info['mix']*info['flux']/info['ratio']*profile(center+offset)

    def render(rng, size):
        return rng.poisson(100+signal, size)+rng.normal(900, info['noise'], size)

    actual = render(np.random.default_rng([info['seed'],3]), (27,27))
    if run.digest(actual.tobytes()) != row['c']:
        raise ValueError('original C mismatch')

    if remove_transient:
        if group != 'transient_C':
            raise ValueError('no transient in C')
        signal = profile(center)*info['flux']

    def predict(m):
        return run.v1.image(np.array(fits[m]['p']), m, -30)

    sky = predict(row['model'])
    rng = np.random.default_rng([info['seed'], 91706 if remove_transient else 91705])
    repeats = render(rng, (1000,27,27))
    keep = np.ones(len(repeats),dtype=bool)
    expected = []
    for null in ('single','fixed'):
        base = predict(null)
        var = 100+info['noise']**2+np.maximum(base-1000,0)

        def gain(C):
            return np.sum((sky-base)*(2*C-sky-base)/var,axis=(-2,-1))

        if not np.isclose(gain(actual), float(row['c_'+null])):
            raise ValueError('original gain mismatch')
        expected.append(gain(1000+signal))
        keep &= gain(repeats)>10
    return [i, mode, group, *[f'{x:.2f}' for x in expected], int(keep.sum())]


def run_checks(folder):
    lines = ['# Does the error persist when only C noise changes?', '',
             'Exploratory follow-up on selected errors only. Fixed A+B fits, identical underlying C scene, 1,000 fresh realizations of C shot and read noise per row. Original C pixels and gains were checked first. No thresholds were changed. These are repeated measurements of a handful of scenes, not independent new fields.', '',
             'Include every V2 control call, every V2 confirmation more than one pixel off target and every V1 hit lost by V2. Expected gains use the noiseless mean of C. With frozen templates and weights each gain is linear in the observed pixels plus a constant. The last column counts confirmations regardless of localization.', '',
             '| Field | Mode | Truth | Expected gain vs single | Expected gain vs fixed | Passed both / 1,000 |',
             '|---|---|---|---:|---:|---:|']
    counterfactuals = []
    with (folder/'summary.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            if r['v2_hit']=='0' and (r['v2_call']=='1' or r['v1_hit']=='1'):
                lines.append('| '+' | '.join(map(str,repeat(r,folder)))+' |')
                if r['group'] == 'transient_C':
                    i, mode, _, s, f_gain, n = repeat(r, folder, remove_transient=True)
                    counterfactuals.append(f'Field {i} ({mode}), removing the C-only transient while keeping the predicted template frozen. Expected gains become {s} against single and {f_gain} against fixed. Both checks pass in {n}/1,000 fresh C noise draws.')
    for line in counterfactuals:
        lines.extend(['', line])
    (folder/'REPEAT.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    run_checks(parser.parse_args().folder)
