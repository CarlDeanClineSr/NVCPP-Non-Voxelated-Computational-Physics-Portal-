"""One 480-evaluation diagnostic pass, preserving the sealed 120-evaluation evidence."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import io
import json
import math
from pathlib import Path
from unittest.mock import patch

import motion_runner as r
from motion_runner import np, p, v, j, require

LIMIT = 480
SCORES = ('D_single','D_fixed','E_single','E_fixed','local','swapped','track')
FLAGS = ('sky_status','sky_reason','fit_failed','failed_ab','failed_abc','exhausted_ab','exhausted_abc')


def flags(obj, kind, limit):
    case = obj['cases'][kind]
    ab = obj['starts'][case['start']]['fits'].values()
    abc = case['fit']['fits'].values()
    sky = v.v2.decide(case['fit'], obj['meta']['angle'])
    require((sky['sky']['status']=='yes') == bool(case['fit']['proposed']), 'proposal mismatch')
    fa, fc = any(not m['ok'] for m in ab), any(not m['ok'] for m in abc)
    # Reused A+B initializations are always converged below the original ceiling.
    return dict(zip(FLAGS, [sky['sky']['status'], sky['reason'], int(fa or fc), int(fa), int(fc),
                           int(any(m['steps']>=limit for m in ab)),
                           int(any(m['calls']>=limit for m in abc))]))


def bad_score(row):
    try:
        return any(not math.isfinite(float(row.get(k))) for k in SCORES)
    except (TypeError, ValueError):
        return True


def reason(row, f):
    reasons = [k for k in FLAGS[3:] if f[k]]
    if not int(row['proposed']):
        reasons.append(f['sky_status'])
    elif bad_score(row):
        reasons.append('invalid_score')
    return '+'.join(reasons)


def outcome(row, f, rule):
    if f['fit_failed']:
        return 'numerical_failure'
    if not int(row['proposed']):
        return f['sky_status']
    if bad_score(row):
        return 'invalid_score'
    if not int(row['D_pass']):
        return 'D_rejected'
    if not int(row['base']):
        return 'E_rejected'
    if not int(row[rule]):
        return 'veto'
    if row['kind']!='positive':
        return 'false_call'
    return 'recovered' if float(row['error'])<=1 else 'mislocalized_call'


def refit(locked, kinds, stars, meta, frame):
    solver = v.least_squares
    require(solver is v.old.least_squares, 'different solvers')
    def extend(*args, **kw):
        require(kw['max_nfev']==120, 'primary budget changed')
        return solver(*args, **dict(kw, max_nfev=LIMIT))
    starts, cases, retried = {}, {}, []
    med = np.median([s['q'] for s in stars], axis=0)
    a, n = meta['angle'], meta['noise']
    with patch.object(v, 'least_squares', extend), patch.object(v.old, 'least_squares', extend):
        for kind in sorted(kinds):
            old = locked['cases'][kind]
            A,B,C = [frame(kind,k)[0] for k in range(3)]
            key = p.digest(np.stack([A,B]).tobytes())
            require(old['start']==key and old['pixels']==p.digest(np.stack([A,B,C]).tobytes()),
                    'different A-C images')
            if key not in starts:
                ab = locked['starts'][key]
                if any(not m['ok'] or m['steps']>=120 for m in ab['fits'].values()):
                    ab = v.decide(v.old.fit_ab(A,B,a,n,med[:3],med[3]),a,med[3])
                    retried.append(key)
                starts[key] = ab
            abc = v.abc(A,B,C,a,n,np.array(locked['center']['q']),starts[key])
            cases[kind] = dict(old,fit=abc)
    return dict(locked, starts=starts, cases=cases, retried_ab=retried, limit=LIMIT)


def job(args):
    folder, dest, i, regime, site, blocks = args
    name = f'{i:03}_{regime}_{site}'
    cal, sha, body = json.loads((folder/(name+'.done')).read_bytes())
    locked = p.read(folder/(name+'.fit'),sha)
    raw = (folder/(name+'.csv.gz')).read_bytes()
    require(p.digest(raw)==body and cal==locked['cal_sha'], 'primary seal mismatch')
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(raw).decode())))
    require([int(z['block']) for z in rows]==[b['block'] for b in blocks], 'wrong schedule')
    require(all(int(z['id'])==i and int(z['seed'])==r.identity(i,True)[0] and z['sha']==sha
                for z in rows), 'identity mismatch')
    before = {k:flags(locked,k,120) for k in locked['cases']}
    reasons = [reason(z,before[z['kind']]) for z in rows]
    chosen = [b for b,w in zip(blocks,reasons) if w]
    kinds = {b['kind'] for b in chosen}
    counts, states = Counter(), Counter()
    after = dict(before)
    retried = {}
    if chosen:
        stars = p.read(folder/f'{i:03}_{regime}.cal',cal)
        meta,truth,frame = r.scene(i,regime,site,True)
        retry = refit(locked,kinds,stars,meta,frame)
        retry.update(primary_sha=sha, primary_csv_sha=body, blocks=[b['block'] for b in chosen])
        path = dest/(name+'.fit')
        token = r.seal(path,p.pack(retry))
        retry = p.read(path,token)
        after.update({k:flags(retry,k,LIMIT) for k in kinds})
        counts['ABC_cases'] += len(kinds)
        counts['AB_cases'] += len(retry['retried_ab'])
        fits = [retry['starts'][k] for k in retry['retried_ab']]
        fits.extend(x['fit'] for x in retry['cases'].values())
        for fit in fits:
            for m in fit['fits'].values():
                counts['retained'] += 1
                counts['failed'] += int(not m['ok'])
                counts['discarded_failed_starts'] += max(0,m.get('failed_starts',0)-int(not m['ok']))
        retried = {z['block']:z for z in r.scores(retry,token,meta,truth,frame,chosen)}
        require(len(retried)==len(chosen) and p.digest(p.pack(retry))==token, 'retry changed')
    table = io.StringIO()
    cols = list(rows[0])+list(FLAGS)+['replay_reason','primary_sha']
    writer = csv.DictWriter(table,fieldnames=cols,lineterminator='\n')
    writer.writeheader()
    changed = []
    for old,why in zip(rows,reasons):
        k = old['kind']
        new = retried[int(old['block'])] if why else old
        f, g = before[k], (after[k] if why else before[k])
        counts['rows'] += 1
        if why:
            for key in ('D_hash','E_hash','id','block','seed','kind','fwhm','true_fwhm'):
                require(str(new[key])==old[key], 'changed input '+key)
            counts['replayed'] += 1
            counts['trigger:'+why] += 1
            counts['resolved_numerical_views'] += int(f['fit_failed'] and not g['fit_failed'])
            counts['changed_proposals'] += int(int(old['proposed'])!=int(new['proposed']))
        group = 'positive' if k=='positive' else 'control'
        changed_rules = []
        for rule in j.RULES:
            a,b = outcome(old,f,rule),outcome(new,g,rule)
            states[group,rule,'primary',a] += 1
            states[group,rule,'secondary',b] += 1
            if int(old[rule])!=int(new[rule]):
                changed_rules.append(rule)
                counts['call_delta:'+group+':'+rule] += int(new[rule])-int(old[rule])
                counts['call_changes:'+group+':'+rule] += 1
        if changed_rules or f!=g or int(old['proposed'])!=int(new['proposed']):
            changed.append((name,k,old['block'],old['direction'],old['fraction'],why,
                            f['sky_status'],g['sky_status'],f['fit_failed'],g['fit_failed'],
                            '|'.join(changed_rules),sha,new['sha']))
        writer.writerow(dict(new,**g,replay_reason=why,primary_sha=sha))
    return table.getvalue(), counts, states, changed


def execute(folder, dest, workers):
    config = json.loads((folder/'run.json').read_bytes())
    require(config['mode']=='development' and config['schedule']==r.SCHEDULE_SHA, 'wrong run')
    for k,h in config['source'].items():
        require(r.digest_file(r.ROOT/(k+'.py'))==h,'source changed '+k)
    for line in (folder/'SHA256SUMS').read_text().splitlines():
        h, file = line.split('  ')
        require(r.digest_file(folder/file)==h, 'damaged primary '+file)
    dest.mkdir()
    schedule = r.schedule()
    tasks = []
    for regime,site in r.SECTIONS:
        group = [b for b in schedule if (b['regime'],b['site'])==(regime,site)]
        for i in range(216):
            seed = r.identity(i,True)[0]
            tasks.append((folder,dest,i,regime,site,[b for b in group if
                         b['first_seed']<=seed<b['first_seed']+b['fields']]))
    totals, states = Counter(), Counter()
    with (dest/'views.csv').open('w',newline='') as views, (dest/'changes.csv').open('w',newline='') as changes:
        changed = csv.writer(changes,lineterminator='\n')
        changed.writerow('case kind block direction fraction trigger primary secondary fail120 fail480 rules sha120 sha480'.split())
        first = None
        with ProcessPoolExecutor(workers) as pool:
            for idx,(buf,counts,labels,modifications) in enumerate(pool.map(job,tasks)):
                header,body = buf.split('\n',1)
                if first is None:
                    first = header
                    views.write(header+'\n')
                require(header==first,'column mismatch')
                views.write(body)
                changed.writerows(modifications)
                states.update(labels)
                totals.update(counts)
                if (idx+1)%216==0:
                    print(idx+1,totals['rows'],totals['replayed'],flush=True)
    require(totals['rows']==425088 and sum(states.values())==425088*16, 'incomplete results')
    totals['primary_manifest'] = r.digest_file(folder/'SHA256SUMS')
    totals['retry_limit'] = LIMIT
    (dest/'counts.json').write_text(json.dumps(dict(totals),indent=2,sort_keys=True)+'\n')
    with (dest/'states.csv').open('w',newline='') as out:
        writer = csv.writer(out,lineterminator='\n')
        writer.writerow(['cohort','rule','stage','state','views'])
        for keys,n in sorted(states.items()):
            writer.writerow([*keys,n])
    sums = ''.join(f'{r.digest_file(f)}  {f.name}\n' for f in sorted(dest.iterdir()))
    r.seal(dest/'SHA256SUMS',sums.encode())
    print(dict(totals))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('destination',type=Path)
    cli.add_argument('--workers',type=int,default=6)
    opts = cli.parse_args()
    execute(opts.folder,opts.destination,opts.workers)
