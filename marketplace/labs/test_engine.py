"""The labs' engine under CPython: python marketplace/labs/test_engine.py <directory of scores.py>"""
import json
import sys
import tempfile

import engine  # from the bundle, by PYTHONPATH

NOTE = """apiVersion: v1
kind: Namespace
metadata: {name: shop}
---
apiVersion: v1
kind: ConfigMap
metadata: {name: menu, namespace: shop}
data: {soup: "borscht"}
"""


def main(scores):
    a = engine.Atelier(scores, tempfile.mkdtemp())
    ask = lambda **r: json.loads(engine.handle(a, json.dumps(r)))
    s = ask(op='night', manifest=NOTE, at='2027-01-01')
    assert s['pieces'][0]['carried'] and not s['pieces'][0]['complete'], s['pieces']
    assert 'no snapshot is complete' in ask(op='restore', manifest=NOTE)['result']['error']
    nights = 1
    while not s['pieces'][0]['complete']:
        s, nights = ask(op='night', manifest=NOTE, at='2027-01-01'), nights + 1
    print('nights', nights, 'pieces', s['pieces'])
    assert ask(op='restore', manifest=NOTE)['result']['same']
    assert not ask(op='restore', manifest=NOTE.replace('borscht', 'solyanka'))['result']['same']
    # The keys: who has which.
    everything = list(engine.HELD)
    r = ask(op='share', cluster=everything, kept=[])['result']
    assert r['thief']['objects'] and not r['owner']['objects']
    r = ask(op='share', cluster=everything[1:], kept=everything[:1])['result']
    assert not r['thief']['objects'] and r['owner']['objects'], r
    assert r['thief']['with'] == 'atelier.key', r
    assert 'does not start' in ask(op='share', cluster=[], kept=everything)['error']
    # A second state, and the first one again.
    changed = NOTE.replace('borscht', 'nothing')
    s = ask(op='night', manifest=changed, at='2027-01-02')
    while not s['pieces'][-1]['complete']:
        s, nights = ask(op='night', manifest=changed, at='2027-01-02'), nights + 1
    print('nights with the delta', nights, s['pieces'][-1])
    assert ask(op='restore', manifest=changed)['result']['same']
    assert ask(op='restore', manifest=NOTE, at='2027-01-01')['result']['same']
    # Losses.
    s = ask(op='open', manifest=NOTE, at='2027-01-01', nights=nights)
    whole = [n['name'] for n in s['nights'] if n['frames']]
    ask(op='damage', name=whole[0])
    r = ask(op='restore', manifest=NOTE)['result']
    assert r['same'] and r['rejected'] == whole[:1], r
    ask(op='lose', names=whole[1:-1])
    assert not ask(op='restore', manifest=NOTE)['result']['objects']
    assert 'needs' in ask(op='night', manifest='kind: Pod', at='2027-01-01')['error']
    assert 'Secrets' in ask(op='night', manifest='{apiVersion: v1, kind: Secret, metadata: {name: a, namespace: b}}',
                            at='2027-01-01')['error']
    print('ok')


if __name__ == '__main__':
    main(sys.argv[1])
