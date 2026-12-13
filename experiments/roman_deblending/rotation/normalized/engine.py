"""Synthetic field rendering and explicit-angle roll decisions."""
import hashlib
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rotation as ref

X, Y = ref.X, ref.Y
HALF = np.sqrt(2**(1/3)-1)


def rng(seed, stream, slot=0, label=0):
    return np.random.default_rng(np.random.SeedSequence([seed, stream, slot, label]))


def profile(row, center, phi):
    c, s = np.cos(phi), np.sin(phi)
    dx, dy = X-center[0], Y-center[1]
    u = (c*dx+s*dy)/row['major']
    v = (c*dy-s*dx)/row['minor']
    k = (1+4*(2**(1/row['beta'])-1)*(u*u+v*v))**(-row['beta'])
    return k/k.sum()


def render(rows, seed, control=False):
    r = rows[0]
    gen = rng(seed, 0)
    center = gen.uniform(-.45, .45, 2)
    azimuth, phi = gen.uniform(0, 2*np.pi, 2)
    offset = r['radius']*np.array([np.cos(azimuth), np.sin(azimuth)])
    star = profile(r, center, phi)
    primary = r['primary_e']*star
    flux = 0 if control else r['primary_e']/r['ratio']
    fixed = flux*profile(r, center+offset, phi)

    def draw(signal, stream, slot=0, label=0):
        g = rng(seed, stream, slot, label)
        return g.poisson(100+signal)+g.normal(900, r['noise_e'], X.shape)

    first = draw(primary+fixed, 1)
    calibration = draw(8000*star, 2)
    repeats = []
    for row in rows:
        a = row['angle_deg']
        sky = flux*profile(r, center+ref.rotate(offset, a), phi)
        if control or a == 0:
            shared = draw(primary+fixed, 3, row['slot'])
            repeats.append([shared]*(1 if control else 3))
        else:
            repeats.append([draw(primary+signal, 3, row['slot'], j)
                            for j, signal in enumerate((fixed, (fixed+sky)/2, sky))])
    return first, calibration, np.array(repeats), center, offset, phi


def calibrate(image, noise):
    """Same single Moffat fit as ref.compare. Recover half-height axes by SVD."""
    sd = np.sqrt(100+noise**2+np.maximum(image-1000, 0))
    j, i = np.unravel_index(gaussian_filter(image, 1).argmax(), image.shape)
    xy = np.clip([i-13, j-13], -8, 8)
    fit = least_squares(lambda p: ((ref.model(p)-image)/sd).ravel(),
                        [1000,.32,.32,0,max(10,image[j,i]-1000),*xy],
                        jac=lambda p: ref.model(p, True)/sd.reshape(-1,1),
                        bounds=([980,.16,.16,-.22,0,-12,-12],
                                [1020,.65,.65,.22,5000,12,12]),
                        x_scale='jac', max_nfev=100, ftol=1e-6)
    _, a, b, h = fit.x[:4]
    matrix = np.array([[a,h],[0,b]])
    width = 2*HALF/np.sqrt(a*b) if fit.success else None
    return width, matrix, int(fit.status), int(np.any(fit.active_mask))


def classify(A, repeats, noise, angles):
    """No injected positions, shape, labels or fluxes enter this function."""
    if len(repeats) != len(angles):
        raise ValueError('wrong angle count')
    stats, _, p, q = ref.compare(A,A,noise)
    parts = q[4:].reshape(2,3)
    bright, faint = parts[np.argsort(-parts[:,0])]
    sd = np.sqrt(100+noise**2+np.maximum(A-1000,0))
    single, fixed = ref.model(p), ref.model(q)
    decisions = []
    for angle, frames in zip(angles, repeats):
        moved = faint.copy()
        moved[1:] = bright[1:]+ref.rotate(faint[1:]-bright[1:], angle)
        sky = ref.model(np.r_[q[:4], bright, moved])
        predictions = np.array([fixed,(fixed+sky)/2,sky])
        for frame in frames:
            scores = np.sum(((frame-predictions)/sd)**2,axis=(1,2))
            u,v,_ = np.argsort(scores)
            margin = scores[v]-scores[u]
            gain = np.sum(((frame-single)/sd)**2)-scores[u]
            if not np.isfinite([*scores,margin,gain]).all():
                raise FloatingPointError('invalid residuals')
            choice = 'uncertain'
            if stats['candidate'] and gain>10 and margin>6:
                choice = ref.CLASSES[u]
            decisions.append(dict(decision=choice, margin=margin, gain=gain,
                                  **dict(zip(('score_fixed','score_mixed','score_sky'),scores))))
    return stats, p, q, decisions


def field(rows, seed, control=False):
    A, C, B, center, offset, phi = render(rows, seed, control)
    noise = rows[0]['noise_e']
    width, matrix, status, bound = calibrate(C, noise)
    stats, p, q, choices = classify(A,B,noise,[r['angle_deg'] for r in rows])
    meta = dict(seed=seed, first_sha256=hashlib.sha256(A.tobytes()).hexdigest(),
                cx=center[0], cy=center[1], dx=offset[0], dy=offset[1], phi_rad=phi,
                cal_width=width, cal_status=status, cal_bound=bound,
                cal_a=matrix[0,0],cal_h=matrix[0,1],cal_b=matrix[1,1],
                fit_ok=stats['ok'], eligible=stats['candidate'], bic=stats['delta_bic'],
                **{f'single{i}':x for i,x in enumerate(p)},
                **{f'double{i}':x for i,x in enumerate(q)})
    labels = ('primary_only',) if control else ref.CLASSES
    records = []
    for k,r in enumerate(rows):
        chord = ref.rotate(offset,r['angle_deg'])-offset
        d = np.linalg.norm(chord)
        if not np.isclose(d,r['displacement_px'],atol=1e-12):
            raise ValueError('chord mismatch')
        u,v = ref.rotate(chord,-np.degrees(phi))
        direction = np.hypot(u/r['major'],v/r['minor'])
        extra = dict(R_direction=direction,R_cal=d/width if width else None,
                     R_cal_direction=np.linalg.norm(matrix@chord)/(2*HALF) if width else None)
        for j,label in enumerate(labels):
            choice = choices[k*len(labels)+j]
            records.append(dict(**r,seed=seed,truth=label,**extra,**choice))
    return meta, records, np.concatenate(([A,C],B.reshape(-1,*X.shape)))
