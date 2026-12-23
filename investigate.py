"""A bounded rule-based investigation agent. No SQL or filesystem inputs from clients."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from pipeline import NAME, SERVICES, REGIONS


class Evidence:
    def __init__(self, path):
        self.uri = Path(path).resolve(strict=True).as_uri() + '?mode=ro'

    def query(self, sql, *args):
        with closing(sqlite3.connect(self.uri, uri=True, timeout=2)) as db:
            db.row_factory = sqlite3.Row
            db.execute('PRAGMA query_only=ON')
            db.execute('PRAGMA trusted_schema=OFF')
            return [dict(r) for r in db.execute(sql, args)]

    def alerts(self, limit=10):
        if type(limit) is not int or not 1 <= limit <= 50:
            raise ValueError('Limit must be in 1..50')
        return self.query('''SELECT * FROM windows WHERE alert=1
            ORDER BY score DESC, minute, service, region LIMIT ?''',limit)

    def window(self, service, region, minute):
        if not (NAME.fullmatch(service) and NAME.fullmatch(region)
                and type(minute) is int and 480 <= minute <= 9999):
            raise ValueError('Invalid investigation key')
        rows = self.query('''SELECT * FROM windows WHERE service=? AND region=?
          AND minute BETWEEN ? AND ? ORDER BY minute''',service,region,minute-15,minute)
        if len(rows) != 16:
            raise ValueError('Unknown window or missing history')
        return rows

    def investigate(self, service, region, minute):
        rows = self.window(service,region,minute)
        event = rows[-1]
        if event['alert'] != 1:
            return dict(state='no_alert', event=event, steps=['inspect'], history=rows)
        steps=['inspect','compare_training']
        base = self.query('''SELECT AVG(p95) p95,AVG(error_rate) error_rate,AVG(requests) requests
             FROM windows WHERE service=? AND region=? AND minute<360''',service,region)[0]
        delta = dict(latency_ratio=event['p95']/max(1,base['p95']),
                     error_pp=100*(event['error_rate']-base['error_rate']),
                     volume_ratio=event['requests']/max(1,base['requests']))
        signals=[]
        if delta['latency_ratio'] >= 1.5:
            signals.append('latency')
        if delta['error_pp'] >= 5:
            signals.append('errors')
        if abs(delta['volume_ratio']-1) >= .4:
            signals.append('volume')
        peers=[]
        if signals:
            steps.append('check_peer_regions')
            peers=self.query('''SELECT region,alert,p95,error_rate FROM windows
                WHERE service=? AND region<>? AND minute=? ORDER BY region LIMIT 127''',
                service,region,minute)
        steps.append('summarize')
        return dict(state='review' if signals else 'inconclusive', steps=steps, event=event,
                    baseline=base,delta=delta,signals=signals,peers=peers,history=rows,
                    scope=('unknown' if not peers else
                           'multiple alerts' if any(r['alert'] for r in peers) else 'one alert'))


def export_fixture():
    # Regenerate independently. Never export records from a caller-supplied database.
    from tempfile import TemporaryDirectory
    from pipeline import simulate, index
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'fixture.sqlite'
        metrics=index(simulate(),path,True)
        source=Evidence(path)
        cases=[source.investigate(r['service'],r['region'],r['minute']) for r in source.alerts(50)]
        assert all(c['event']['service'] in SERVICES and c['event']['region'] in REGIONS for c in cases)
        Path('web/cases.json').write_text(json.dumps(cases,separators=(',',':')))
        Path('web/metrics.json').write_text(json.dumps(metrics,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--export-demo',action='store_true')
    parser.add_argument('--db',default='trace.sqlite')
    args=parser.parse_args()
    if args.export_demo:
        export_fixture()
    else:
        engine=Evidence(args.db)
        for item in engine.alerts(5):
            report=engine.investigate(item['service'],item['region'],item['minute'])
            print(json.dumps({k:v for k,v in report.items() if k!='history'}))
