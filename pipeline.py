"""Aggregate ordered request streams, fit a detector and build an investigation index."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import sqlite3
import time

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, precision_recall_fscore_support

SERVICES = ('checkout', 'search', 'catalog', 'delivery')
REGIONS = ('east', 'west', 'central')
NAME = re.compile(r'[a-z][a-z0-9_-]{0,31}')
# Labels are consulted only by the fixture generator and evaluation.
INCIDENTS = [(490, 511, 'checkout', 'east', 'latency'),
             (529, 550, 'search', 'west', 'errors'),
             (587, 606, 'delivery', 'central', 'both'),
             (630, 652, 'catalog', 'west', 'latency'),
             (670, 680, 'checkout', 'central', 'errors'),
             (695, 705, 'search', 'east', 'both')]


def incident(minute, service, region):
    return next((kind for a,b,s,r,kind in INCIDENTS
                 if a <= minute < b and s == service and region == r), None)


def simulate():
    rng = np.random.default_rng(1941)
    for minute in range(720):
        for i, service in enumerate(SERVICES):
            for region in REGIONS:
                fault = incident(minute, service, region)
                count = int(rng.poisson(128 + 14*math.sin(minute/40)))
                scale = (70 + 22*i) * (2.8 if fault in ('latency', 'both') else 1)
                p = .16 if fault in ('errors', 'both') else .008
                latency = rng.lognormal(math.log(scale), .36, count)
                failed = rng.random(count) < p
                for ms, err in zip(latency, failed):
                    yield minute, service, region, float(ms), int(err)


def read_csv(path):
    with open(path, encoding='utf-8', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != ['minute','service','region','latency_ms','error']:
            raise ValueError('Unexpected CSV columns')
        for row in reader:
            minute, service, region, ms, error = row
            yield int(minute), service, region, float(ms), int(error)


def aggregate(rows):
    """Bound raw-event memory to one minute. Minute IDs are relative to stream start."""
    minute, buckets = -1, {}
    def flush():
        for (service, region), (samples, errors) in sorted(buckets.items()):
            yield (minute, service, region, len(samples),
                   float(np.quantile(samples, .95)), errors / len(samples))
    for m, service, region, ms, err in rows:
        if not (0 <= m < 10_000 and m >= minute and NAME.fullmatch(service)
                and NAME.fullmatch(region) and 0 <= ms <= 600_000 and err in (0,1)):
            raise ValueError('Invalid or out-of-order event')
        if m != minute:
            yield from flush()
            minute, buckets = m, {}
        key = (service, region)
        if key not in buckets and len(buckets) >= 128:
            raise ValueError('Too many groups in a minute')
        vals = buckets.setdefault(key, [[], 0])
        if len(vals[0]) >= 10000:
            raise ValueError('Group exceeds per-minute limit')
        vals[0].append(ms)
        vals[1] += err
    yield from flush()


def index(rows, output, synthetic=False):
    # Refuse to replace a previous index on an accidental rerun.
    target = Path(output)
    with target.open('xb'):
        pass
    db = sqlite3.connect(target)
    try:
        db.execute('''CREATE TABLE windows(
            minute INTEGER, service TEXT, region TEXT, requests INTEGER, p95 REAL,
            error_rate REAL, score REAL, alert INTEGER, PRIMARY KEY(minute, service, region))''')
        db.executemany('INSERT INTO windows VALUES (?,?,?,?,?,?,NULL,NULL)', aggregate(rows))
        db.execute('CREATE INDEX timeline ON windows(service,region,minute)')
        groups = db.execute('SELECT DISTINCT service,region FROM windows ORDER BY 1,2').fetchall()
        if not 1 <= len(groups) <= 128:
            raise ValueError('Expected 1 to 128 distinct groups')
        truth, scores, flags, robust = [], [], [], []
        for s, r in groups:
            samples = db.execute('SELECT minute,requests,p95,error_rate FROM windows WHERE service=? AND region=? ORDER BY minute',(s,r)).fetchall()
            matrix = np.array(samples)
            minutes = matrix[:,0]
            if not np.array_equal(minutes,np.arange(len(minutes))) or len(minutes)<=480:
                raise ValueError('Each group needs continuous minutes 0 through at least 480')
            x = matrix[:,1:]
            detector = IsolationForest(n_estimators=96, random_state=73, n_jobs=1)
            detector.fit(x[:360])
            raw = -detector.score_samples(x)
            # Compare a group to its own clean validation range.
            cutoff = float(np.quantile(raw[360:480],.99))
            normalized = raw[480:]/cutoff
            db.executemany('UPDATE windows SET score=?,alert=? WHERE minute=? AND service=? AND region=?',
                           ((float(v),int(v>1),m,s,r) for m,v in enumerate(normalized,480)))
            if synthetic:
                med = np.median(x[:360],axis=0)
                mad = np.maximum(np.median(np.abs(x[:360]-med),axis=0),[1,1,.005])
                z = np.max(np.abs(x-med)/mad,axis=1)
                robust.extend((z[480:]/max(.01,np.quantile(z[360:480],.99))).tolist())
                truth.extend(bool(incident(m,s,r)) for m in range(480,len(x)))
                scores.extend(normalized.tolist())
                flags.extend((normalized>1).tolist())
        db.execute('CREATE INDEX flagged ON windows(alert,score DESC)')
        events, windows, alerts = db.execute('SELECT SUM(requests), COUNT(*), SUM(alert) FROM windows').fetchone()
        report = dict(events=events,windows=windows,alerts=alerts,groups=len(groups),synthetic=synthetic)
        if synthetic:
            p,r,f,_=precision_recall_fscore_support(truth,flags,average='binary',zero_division=0)
            report.update(test=len(truth), positives=sum(truth),precision=float(p),recall=float(r),
                          f1=float(f),average_precision=float(average_precision_score(truth,scores)))
            p,r,f,_=precision_recall_fscore_support(truth,np.array(robust)>1,average='binary',zero_division=0)
            report['robust_baseline']=dict(precision=float(p),recall=float(r),f1=float(f),
                                           average_precision=float(average_precision_score(truth,robust)))
        db.commit()
        return report
    except Exception:
        db.close()
        target.unlink(missing_ok=True)
        raise
    finally:
        db.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--csv',type=Path,help='Ordered event CSV, defaults to the seeded demo')
    parser.add_argument('--db',type=Path,default=Path('trace.sqlite'))
    args=parser.parse_args()
    start=time.perf_counter()
    result=index(read_csv(args.csv) if args.csv else simulate(),args.db,not args.csv)
    print(json.dumps(result,indent=2))
    print(f'Elapsed {time.perf_counter()-start:.2f}s')
    if not args.csv:
        Path('web/metrics.json').write_text(json.dumps(result,indent=2))
