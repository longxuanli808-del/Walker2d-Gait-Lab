"""Blind all 40 trials from each published R0/R1 pair, including falls.

Only review.html is for reviewers. Do not replace a previously shuffled
packet or write any ratings while collecting and checking footage.
"""
import csv
import json
import subprocess
import sys
from audit_motion import HOME, SOURCE, DEST, committed, source_meta

BLIND = HOME.parent / 'p4e/blind'
sys.path.insert(0, str(BLIND))
import review


def verify(out, files):
    by_id = {}
    with (out / 'private/answer-key.csv').open(encoding='utf8', newline='') as stream:
        for r in csv.DictReader(stream):
            assert r['trial'] not in by_id
            by_id[r['trial']] = r
    html = (out / 'review.html').read_text(encoding='utf8')
    payload = json.loads(html.split('<script type="application/json" id="data">', 1)[1]
                        .split('</script>', 1)[0])
    assert set(payload) == {'packet', 'trials'}
    assert len(payload['trials']) == len(by_id) == 40
    raw = {(key['source'], key['start']): (shown, key)
           for file in files for shown, key in review.records(file)}
    assert len(raw) == 40
    for trial in payload['trials']:
        row = by_id.pop(trial['id'])
        shown, key = raw.pop((row['source'], row['start']))
        assert trial == dict(id=trial['id'], **shown)
        assert row['packet'] == payload['packet']
        assert all(row[k] == str(v) for k, v in key.items())
    assert not raw and not by_id
    assert len(list((out / 'stills').glob('*.png'))) == 6
    print(out / 'review.html', 'verified 40 blinded trials')


def main(folder=SOURCE, dest=DEST):
    for case, seed, files in committed(folder):
        if len(files) != 2:
            print(case, seed, 'R0 only, no paired packet')
            continue
        a, b = (source_meta(path) for path in files)
        assert a['train_seed'] == b['train_seed'] == seed
        assert [(r['start'], r['initial_hash']) for r in a['episodes']] == [
            (r['start'], r['initial_hash']) for r in b['episodes']]
        out = dest / 'Review' / str(seed)
        if not out.exists():
            subprocess.run([sys.executable, '-B', str(BLIND / 'review.py'), '--out', str(out),
                            '--montages', '6', *map(str, files)], check=True)
        verify(out, files)


if __name__ == '__main__':
    main()
