"""Original V2.4 close controls. Reproduce E, then dissect frozen predictions."""
import csv
import gzip
import json
import lzma
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import fine_v24 as f


def score(obs, pred, null, noise):
    """Per-pixel decrease in weighted squared error using the chosen null variance."""
    var = 100 + noise**2 + np.maximum(null - 1000, 0)
    return ((obs - null)**2 - (obs - pred)**2) / var


def inspect(meta, fit, frame, stars, row):
    n = meta['noise']
    delta = f.det.shift(4, row['direction'])
    q = f.cal.estimate(stars, 'bilinear', delta)['q']
    E = frame(4, delta)
    if f.p.digest(E.tobytes()) != row['E_hash']:
        raise ValueError('E input differs from original')
    t = fit['template']
    pars = np.array(fit['fits'][t]['p'])
    primary = pars[5:7] + delta - np.rint(delta)
    sky = primary + f.v.rot(-90) @ pars[7:9]
    angle = np.random.default_rng([meta['seed'], 304]).uniform(0, 360)
    ghost = (meta['center'] + f.v.rot(-90) @ meta['offset']
             + f.v.rot(angle) @ [0.3, 0] - np.rint(delta))
    dist = np.linalg.norm(ghost - sky)
    def image(key):
        return f.p.prediction(fit, key, delta, -90, q)
    pred = image(t)
    # Preserve everything but the rotating source, including any mixed component.
    scale = q[0]*q[1]*(q[3]-1) / (pars[1]*pars[2]*(fit['beta']-1))
    def component(xy):
        return f.v.old.model(np.r_[0, q[:3], pars[-1]*scale, xy], beta=q[3])
    drop = pred - component(sky)
    nulls = dict(single=image('single'), fixed=image('fixed'), drop=drop)
    out = dict(id=meta['id'], direction=row['direction'], gap=meta['gap'], template=t,
               call=int(row['call']), sky_x=sky[0], sky_y=sky[1], ghost_x=ghost[0],
               ghost_y=ghost[1], offset_px=dist, primary_x=primary[0], primary_y=primary[1])
    arrays = dict(res_pred=E - pred, q=q)
    for key, null in nulls.items():
        gain = score(E, pred, null, n)
        out[key] = gain.sum()
        arrays['gain_' + key] = gain
        arrays['res_' + key] = E - null
        if key != 'drop':
            np.testing.assert_allclose(out[key], float(row['E_' + key]), atol=1e-8, rtol=1e-10)
    # Exploratory central aperture. Preserve all other pixels as a complement.
    radius = np.hypot(f.v.old.X - sky[0], f.v.old.Y - sky[1])
    out['inside_1p5'] = arrays['gain_single'][radius <= 1.5].sum()
    out['outside_1p5'] = out['single'] - out['inside_1p5']
    # Move only the same frozen, calibrated component. Hold flux and shape fixed.
    axis = np.linspace(-0.5, 1.5, 101)
    models = np.stack([drop + component(sky + a*(ghost - sky)) for a in axis])
    for key, null in nulls.items():
        values = score(E, models, null, n).sum(axis=(1, 2))
        np.testing.assert_allclose(values[25], out[key], atol=1e-8)
        arrays['slice_' + key] = values
        out[key + '_at_ghost'] = values[75]
    arrays['slice_px'] = axis*dist
    out['best_slice_px'] = arrays['slice_px'][arrays['slice_single'].argmax()]
    # Scan a 12 x 12 px area centered on the predicted source, at 0.5 px spacing.
    grid = np.arange(-6, 6.01, .5)
    u, v = np.meshgrid(grid, grid)
    x = f.v.old.X - sky[0] - u[..., None, None]
    y = f.v.old.Y - sky[1] - v[..., None, None]
    psf = (1+(q[0]*x+q[2]*y)**2+(q[1]*y)**2)**(-q[3])
    model = drop + pars[-1]*scale*psf
    arrays['surface_single'] = score(E, model, nulls['single'], n).sum(axis=(2, 3))
    np.testing.assert_allclose(arrays['surface_single'][12, 12], out['single'], atol=1e-8)
    return out, arrays


def run():
    source = Path(__file__).resolve().parent / 'fine_evidence'
    target = Path('close_maps')
    target.mkdir(exist_ok=True)
    with lzma.open(source / 'decisions.csv.xz', 'rt') as stream:
        rows = [r for r in csv.DictReader(stream) if r['kind'] == 'aligned'
                and r['method'] == 'bilinear' and float(r['distance']) == 4]
    ids = sorted({int(r['id']) for r in rows if int(r['call'])})
    if len(ids) != 12 or sum(int(r['call']) for r in rows) != 19:
        raise ValueError('unexpected source table')
    summary, arrays = [], []
    with ZipFile(source / 'fits.zip') as z:
        for i in ids:
            raw = z.read(f'{i:03}.abc')
            fit = json.loads(gzip.decompress(raw))['aligned']['fit']
            meta, truth, frame = f.scene(i, 'aligned')
            stars = f.cal.stars(meta['seed'], meta['noise'], truth)
            for r in rows:
                if int(r['id']) == i:
                    if f.p.digest(raw) != r['sha']:
                        raise ValueError('incorrect ABC hash')
                    stats, tiles = inspect(meta, fit, frame, stars, r)
                    summary.append(stats)
                    arrays.append(tiles)
    if len(summary) != 96:
        raise ValueError('incomplete replay')
    with (target / 'pixel_summary.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(summary)
    np.savez_compressed(target / 'pixels.npz',
                        **{k: np.stack([a[k] for a in arrays]).astype('f4') for k in arrays[0]},
                        id=[r['id'] for r in summary], direction=[r['direction'] for r in summary])
    return summary, arrays, target


def plot(summary, arrays, target):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    import matplotlib.patheffects as fx

    ink, muted, teal, amber, sky = '#102e41', '#446277', '#087967', '#ae4906', '#523a95'
    fig, axes = plt.subplots(2, 4, figsize=(13.2, 7.15), width_ratios=[1, 1, 1, 1.43])
    fig.subplots_adjust(left=.059, right=.97, top=.757, bottom=.139, wspace=.235, hspace=.26)
    fig.text(.061, .944, 'NVCPP    /    V2.4     •     SYNTHETIC CONTROL 122', color=teal,
             fontsize=10, weight='bold')
    fig.text(.06, .884, 'A false confirmation can score well away from the ghost',
             color=ink, weight='bold', fontsize=20)
    marks = [('primary', 'Primary', '+', 'black'), ('sky', 'Sky prediction', 'o', sky),
             ('ghost', 'Injected ghost', 'D', amber)]
    legend = [Line2D([], [], color=c, marker=m, lw=0, mfc='none', mew=1.8, ms=8, label=t)
              for k, t, m, c in marks]
    fig.legend(handles=legend, loc='upper left', bbox_to_anchor=(.05, .868), ncol=3,
               frameon=False, columnspacing=1.5, handletextpad=.25, fontsize=10, labelcolor=ink)
    fig.text(.61, .833, 'Exposure E   /   4 px shift   /   bilinear calibration', color=muted, fontsize=11)
    for ax, title in zip(axes[0], ('Single-star residual', 'Sky-model residual',
                                  'Pixel gain vs single', 'Move the secondary only')):
        ax.set_title(title, fontsize=11.5, color=ink, weight='bold', pad=10)
    for group, direction in enumerate(['W', 'E']):
        index = next(i for i,r in enumerate(summary) if r['id']==122 and r['direction']==direction)
        item, tiles = summary[index], arrays[index]
        label = ('West  •  false call', 'East  •  rejected')[group]
        axes[group, 0].set_ylabel(label, fontsize=11, color=ink, weight='bold', labelpad=7)
        for ax, key, limit in zip(axes[group], ('res_single','res_pred','gain_single'), (85,85,16)):
            ax.imshow(tiles[key], origin='lower', cmap='RdBu_r', interpolation='nearest',
                      vmin=-limit, vmax=limit, extent=(-13.5,13.5,-13.5,13.5))
            ax.set(xticks=[], yticks=[], xlim=(-7.5,7.5), ylim=(-5.5,9.5))
            for spine in ax.spines.values():
                spine.set_visible(False)
            for k, _, m, c in marks:
                ax.plot(item[k+'_x'], item[k+'_y'], marker=m, mfc='none', mec=c,
                        markersize=11, mew=1.9, path_effects=[fx.withStroke(linewidth=3.8,foreground='w')])
        ax = axes[group, 3]
        x, y = tiles['slice_px'], tiles['slice_single']
        ax.set(xlim=(-2.4, 6.55), ylim=(-185,360), xticks=[-2,0,2,4,6], yticks=[-100,0,100,200,300])
        ax.spines[:].set_visible(False)
        ax.tick_params(colors=muted, labelsize=9, length=0)
        ax.grid(axis='y', color='#dce5ea')
        ax.axhline(10, color='#b75e30', lw=1.4, linestyle=(0,(3,3)))
        ax.plot(x,y,lw=2.5,color=teal)
        for j, mark in zip((25,75), marks[1:]):
            alpha = -32 if j==25 else 13
            ax.plot(x[j], y[j], marker=mark[2], ms=8, mew=2, mec=mark[3], mfc='white')
            ax.text(x[j],y[j]+alpha, f'{y[j]:+.1f}', va='top' if j==25 else 'bottom',
                    color=mark[3], weight='bold', ha='center', fontsize=10)
    axes[1,3].set_xlabel('Offset toward the ghost (px)', color=ink, labelpad=4)
    fig.text(.06, .075, 'Residuals show observed minus predicted counts (±85). Pixel gains span ±16. '
             'Red is positive, blue negative. Each crop is 15 × 15 px.', color=muted, fontsize=10)
    fig.text(.06, .035, 'Curves show weighted improvement over the single-star model across all 27 × 27 pixels. '
             'The dashed line marks the +10 requirement for this comparison.', color=muted, fontsize=10)
    fig.savefig(target / 'field122.png', dpi=160)
    plt.close(fig)


if __name__ == '__main__':
    plot(*run())
