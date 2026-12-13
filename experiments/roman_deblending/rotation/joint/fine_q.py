"""Compare raw shift and Q with whole synthetic fields held out."""
import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.special import expit


def fit_predict(train, y, test):
    """Two-parameter ridge logistic model with training-only standardization."""
    center = train.mean()
    scale = max(train.std(), 1e-10)
    x = np.column_stack([np.ones(len(train)), (train - center) / scale])
    coef = np.zeros(2)
    penalty = 1e-4
    for _ in range(100):
        p = expit(x @ coef)
        grad = x.T @ (p - y) / len(y) + penalty * coef
        h = ((p * (1 - p))[:, None] * x).T @ x / len(y)
        step = np.linalg.solve(h + penalty * np.eye(2), grad)
        coef -= step
        if np.linalg.norm(step) < 1e-9:
            return expit(coef[0] + coef[1] * (test - center) / scale)
    raise RuntimeError('logistic fit failed to converge')


def scores(ids, features, outcome):
    fields, index = np.unique(ids, return_inverse=True)
    if len(fields) < 6:
        raise ValueError('need at least six distinct fields')
    order = np.random.default_rng(240125).permutation(len(fields))
    folds = (order % 6)[index]
    prediction = np.zeros((len(ids), 4))
    for k in range(6):
        test = folds == k
        train = ~test
        prediction[test, 0] = outcome[train].mean()
        for j, values in enumerate(features.T, start=1):
            prediction[test, j] = fit_predict(values[train], outcome[train], values[test])
    loss = (prediction - outcome[:, None])**2
    return np.array([(np.bincount(index, weights=y) / np.bincount(index)).mean()
                     for y in loss.T])


def read_rows(folder):
    groups = {}
    with (folder / 'decisions.csv').open(newline='') as stream:
        for r in csv.DictReader(stream):
            if r['kind'] in ('sky', 'mixed'):
                label, outcome = 'Recovery', r['hit']
            elif r['kind'] == 'aligned':
                label, outcome = 'Near-aligned false call', r['call']
            else:
                continue
            if outcome not in ('0', '1'):
                raise ValueError('expected binary outcome')
            key = (r['id'], r['distance'], r['direction'])
            sample = groups.setdefault((label, r['method']), {})
            if key in sample:
                raise ValueError('duplicate replay')
            sample[key] = [float(r[f]) for f in ('distance', 'Q', 'true_Q')] + [int(outcome)]
    return groups


def run(folder):
    groups = read_rows(folder)
    lines = [
        '# Does normalizing detector motion improve prediction?', '',
        'Q is the detector translation in pixels divided by the estimated area-equivalent '
        'full width at half maximum at E. The injected Q column uses simulation truth as a diagnostic.', '',
        'Lower Brier scores indicate smaller mean squared probability errors. The difference '
        'is the estimated-Q score minus the pixel score. Negative values favor Q.', '',
        '| Outcome | Calibration | Fields | Constant | Pixels | Estimated Q | Injected Q | Difference |',
        '|---|---|---:|---:|---:|---:|---:|---:|'
    ]
    with (folder / 'q_bins.csv').open('w', newline='') as stream:
        w = csv.writer(stream)
        w.writerow(['outcome', 'method', 'q_lower_inclusive', 'q_upper_exclusive',
                    'distinct_fields', 'replays', 'events', 'replay_rate', 'mean_field_rate'])
        for label in ('Recovery', 'Near-aligned false call'):
            for method in ('local', 'bilinear'):
                sample = groups[label, method]
                keys = sorted(sample)
                ids = np.array([k[0] for k in keys])
                fields, count = np.unique(ids, return_counts=True)
                if not np.all(count == 72):
                    raise ValueError('each field needs nine shifts in eight directions')
                data = np.asarray([sample[k] for k in keys])
                if not np.isfinite(data).all() or np.any(data[:, :3] <= 0):
                    raise ValueError('nonfinite values or nonpositive displacements')
                values, y = data[:, :3], data[:, -1]
                s = scores(ids, values, y)
                lines.append(f'| {label} | {method} | {len(fields)} | '
                             + ' | '.join(f'{v:.6f}' for v in s) + f' | {s[2]-s[1]:+.6f} |')
                bins = np.floor(values[:, 1] * 10).astype(int)
                for b in np.unique(bins):
                    mask = bins == b
                    selected = y[mask]
                    unique, idx, num = np.unique(ids[mask], return_inverse=True, return_counts=True)
                    field_rate = (np.bincount(idx, weights=selected) / num).mean()
                    w.writerow([label, method, b / 10, (b + 1) / 10, len(unique), len(selected),
                                int(selected.sum()), selected.mean(), field_rate])
    lines += [
        '', '## Reading the comparison', '',
        'Six deterministic folds hold out entire field IDs, including all 72 replays per field. '
        'The two calibration methods use the same partition for a given outcome. '
        'A constant model predicts the training event rate. Each single-predictor logistic model '
        'uses training-set standardization and a ridge penalty of 0.0001 on both coefficients '
        'in the mean-loss objective. Scores average over replays within a field and then over fields.', '',
        'The accompanying q_bins.csv groups estimated Q into intervals of 0.1. '
        'The mean field rate gives each represented field equal weight within its bin. '
        'The mix of fields varies between bins and individual fields can appear in multiple bins.', '',
        'This exploratory comparison asks whether one scalar predicts outcomes on unseen '
        'development fields. The models do not condition on roll, brightness or direction. '
        'Small score differences can be unstable and the rankings cannot establish a universal '
        'threshold. Acceptance is evaluated on the preselected pixel grid.', ''
    ]
    (folder / 'Q.md').write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    run(parser.parse_args().folder)
