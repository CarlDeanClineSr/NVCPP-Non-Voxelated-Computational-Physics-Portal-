"""Development-only V2 decision layer. Call seal before generating the repeat."""
import hashlib
import json
import numpy as np
import joint_fit as v1

SINGLE_GAIN = 10.0
OTHER_GAP = 6.0
C_GAIN = 10.0
SKY = ('sky', 'mixed')
NULLS = ('single', 'fixed')


def _check(blob, sha):
    if hashlib.sha256(blob).hexdigest() != sha:
        raise ValueError('record changed')
    return json.loads(blob)


def _pack(data):
    raw = json.dumps(data, allow_nan=False, sort_keys=True).encode()
    return raw, hashlib.sha256(raw).hexdigest()


def _component(fits, alternative, other):
    """Compare a feature-containing family to each of its two alternatives."""
    name = min((alternative, 'mixed'), key=lambda m: fits[m]['bic'])
    best = fits[name]['bic']
    delta = {m: float(fits[m]['bic'] - best) for m in ('single', other)}
    if delta['single'] > SINGLE_GAIN and delta[other] > OTHER_GAP:
        status = 'yes'
    elif min(delta.values()) < -OTHER_GAP:
        status = 'no'  # the best model without this feature is clearly ahead
    else:
        status = 'uncertain'
    return dict(model=name, delta=delta, status=status)


def decide(joint, angle):
    """No V1 classification, truth or C pixels are used for the two questions."""
    fits = joint['fits']
    if not np.isfinite(angle) or any(
            not np.isfinite([f['bic'], *f['p']]).all() for f in fits.values()):
        raise ValueError('nonfinite fit')
    sky = _component(fits, 'sky', 'fixed')
    artifact = _component(fits, 'fixed', 'sky')
    best = min(v1.NAMES, key=lambda m: fits[m]['bic'])
    p = fits[best]['p']
    reason = None
    if not all(f['ok'] for f in fits.values()):
        reason = 'optimizer_failure'
    elif fits[best]['boundary']:
        reason = 'boundary'
    elif abs(np.sin(np.deg2rad(angle) / 2)) < 1e-10:
        reason = 'no_rotation'
    elif best != 'single' and max(p[9:]) >= p[4]:
        reason = 'primary_ambiguous'
    if reason:
        sky['status'] = artifact['status'] = 'uncertain'
    return dict(sky=sky, artifact=artifact, winner=best,
                reason=reason or ('proposed' if sky['status'] == 'yes' else 'no_proposal'))


def seal(A, B, angle, noise=6., shape=None, repeat_angle=-30.):
    """Keep V1 bytes intact and bind V2 decisions and repeat orientation to them."""
    if not np.isfinite(repeat_angle):
        raise ValueError('invalid repeat angle')
    raw, sha = v1.seal(A, B, angle, noise, shape)
    q = decide(_check(raw, sha)['joint'], angle)
    return _pack(dict(v1=raw.decode(), v1_sha=sha, v2=q, repeat_angle=float(repeat_angle)))


def confirm(blob, digest, C):
    """Evaluate the frozen prediction once against both frozen backgrounds."""
    record = _check(blob, digest)
    raw, sha = record['v1'].encode(), record['v1_sha']
    data = _check(raw, sha)
    t = record['repeat_angle']
    label, old_gain = v1.confirm(raw, sha, C, t)['joint']
    q = record['v2']
    old = data['joint']['choice']
    proposed = q['sky']['status'] == 'yes'
    if old in SKY and (not proposed or old != q['sky']['model']):
        raise AssertionError('lost V1 candidate before confirmation')
    gains = {}
    if proposed:
        fits = data['joint']['fits']

        def predict(m):
            return v1.image(np.asarray(fits[m]['p']), m, t)

        pred = predict(q['sky']['model'])
        for m in NULLS:
            base = predict(m)
            var = 100 + data['noise']**2 + np.maximum(base - 1000, 0)
            gains[m] = float(np.sum(((C-base)**2 - (C-pred)**2) / var))
            if not np.isfinite(gains[m]):
                raise ValueError('nonfinite C gain')
        if old in SKY and old_gain != gains[data['null']]:
            raise AssertionError('V1 comparison changed')
    veto = [m for m in gains if gains[m] <= C_GAIN]
    return dict(v1_label=label, v1_gain=old_gain, gains=gains, veto=veto,
                confirmed=proposed and not veto, artifact_ab=q['artifact']['status'])
