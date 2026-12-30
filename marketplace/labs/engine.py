"""The labs' side of Mnemosyne: a small atelier in the browser.

The browser runs this file and the project's own modules in Pyodide. The sealing, the fountain, the weaving
into scores and the restore are mnemosyne.weave, mnemosyne.state.ledger and mnemosyne.restore as an atelier runs
them. The scores were composed when the site was built (scores.py). The cluster is imitated: its state is the
manifest in the editor.
"""
import json
from pathlib import Path
import re
import shutil

from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
import yaml

from mnemosyne.restore import recover_works
from mnemosyne.state.ledger import Ledger
from mnemosyne.weave import carry, schools, surface
from mnemosyne.weave.keys import WritingKey, public_hex

HELD = ('owner.key', 'atelier.key', 'owner public key')


def cluster(manifest):
    """The objects of the imitated cluster."""
    try:
        objects = [d for d in yaml.safe_load_all(manifest) if d]
    except yaml.YAMLError as exc:
        raise ValueError(f'the manifest is not YAML: {str(exc).splitlines()[0]}') from None
    for o in objects:
        if not isinstance(o, dict) or not o.get('apiVersion') or not o.get('kind') \
                or not (o.get('metadata') or {}).get('name'):
            raise ValueError('every object needs apiVersion, kind and metadata.name')
        if o['kind'] != 'Namespace' and not o['metadata'].get('namespace'):
            raise ValueError(f'{o["kind"]} {o["metadata"]["name"]} needs metadata.namespace')
        if o['kind'] == 'Secret':
            raise ValueError('an atelier does not read Secrets')
    if not objects:
        raise ValueError('the cluster is empty')
    return objects


class Atelier:
    def __init__(self, scores, home):
        self.scores, self.home = Path(scores), Path(home)
        self.catalogue = json.loads((self.scores/'scores.json').read_text())
        self.open()

    def open(self):
        shutil.rmtree(self.home, ignore_errors=True)
        self.works = self.home/'works'
        self.works.mkdir(parents=True)
        self.owner, self.key = X25519PrivateKey.generate(), X25519PrivateKey.generate()
        self.nights, self.damaged = [], set()

    def night(self, manifest, at):
        """One night: the state of the cluster joins the ledger, and one score carries what it can."""
        writing = WritingKey(self.key, self.owner.public_key())
        ledger = Ledger(self.home/'ledger')
        ledger.observe(cluster(manifest), at, writing.public_key())
        composed = self.catalogue[len(self.nights) % len(self.catalogue)]
        before = surface.read(self.scores/composed['file'])
        name = f'night-{len(self.nights) + 1:02d}'
        report, _ = carry.carry(ledger, [(name, before, composed['school'])], writing, self.works)
        self.nights.append({'name': name, 'at': at, 'school': composed['school'].replace('_', ' '),
                            'frames': report['frames'], 'places': self.places(name, composed) if report['frames'] else []})

    def places(self, name, composed, count=6):
        """The first loudnesses that carry data: as composed, and as woven."""
        before = schools.slots(surface.read(self.scores/composed['file']))
        after = schools.slots(surface.read(self.works/f'{name}.musicxml'))
        return [[float(a.get('dynamics')), float(b.get('dynamics'))] for (a, _), (b, _) in zip(before, after)][:count]

    def lose(self, names):
        for name in names:
            (self.works/f'{name}.musicxml').unlink(missing_ok=True)

    def damage(self, name):
        """Somebody rewrites one loudness of a score."""
        path = self.works/f'{name}.musicxml'
        root = surface.read(path)
        sound, options = schools.slots(root)[0]
        now = float(sound.get('dynamics'))
        sound.set('dynamics', str(next(o for o in options if o != now)))
        surface.write(root, path)
        self.damaged.add(name)

    def restore(self, private, at=None):
        """What `mnemo restore --dry-run` finds with this private key."""
        found = {'objects': None, 'error': None, 'moment': None}
        try:
            _, objects, report = recover_works(self.works, private, at=at or None)
        except (ValueError, PermissionError) as exc:
            return {**found, 'error': str(exc)}
        return {**found, 'objects': yaml.safe_dump_all(objects, sort_keys=False), 'decoded': len(report['decoded']),
                'rejected': [Path(p).stem for p in report['rejected']], 'moment': report['moment']['moment']}

    def share(self, held):
        """Restore with what somebody holds; the public keys open nothing."""
        for name, private in (('owner.key', self.owner), ('atelier.key', self.key)):
            if name in held:
                result = self.restore(private)
                if result['objects'] or name == held[-1]:
                    return {**result, 'with': name}
        return {'objects': None, 'with': None, 'error': 'there is no private key to try'}

    def state(self):
        path = self.home/'ledger/ledger.json'
        pieces = json.loads(path.read_text())['pieces'] if path.exists() else []
        kept = {p.stem for p in self.works.glob('*.musicxml')}
        return {'ownerPublic': public_hex(self.owner.public_key()), 'atelierPublic': public_hex(self.key.public_key()),
                'nights': [{**n, 'kept': n['name'] in kept, 'damaged': n['name'] in self.damaged} for n in self.nights],
                'pieces': [{k: p[k] for k in ('kind', 'at', 'k', 'carried', 'target', 'complete')} for p in pieces]}


def same(manifest, restored):
    """Whether a restore returned the state in the editor."""
    from mnemosyne.state.ledger import digests, members
    return bool(restored) and digests(members(cluster(manifest))) == digests(members(cluster(restored)))


def handle(atelier, request):
    """One request of a page; JSON in and out."""
    r = json.loads(request)
    op, result = r['op'], None
    try:
        if op == 'open':
            atelier.open()
            for _ in range(r.get('nights', 0)):
                atelier.night(r['manifest'], r['at'])
        elif op == 'night':
            for _ in range(r.get('count', 1)):
                atelier.night(r['manifest'], r['at'])
        elif op == 'lose':
            atelier.lose(r['names'])
        elif op == 'damage':
            atelier.damage(r['name'])
        elif op == 'restore':
            result = atelier.restore(atelier.owner, r.get('at'))
            result['same'] = same(r['manifest'], result['objects'])
        elif op == 'share':
            held = [h for h in HELD if h in r['cluster']]
            kept = [h for h in HELD if h in r['kept']]
            if 'atelier.key' not in held or 'owner public key' not in held:
                raise ValueError('the atelier does not start: it needs atelier.key and the owner public key')
            result = {'thief': atelier.share(held), 'owner': atelier.share(kept)}
        else:
            raise ValueError(f'no such request: {op}')
    except (ValueError, FileNotFoundError) as exc:
        return json.dumps({'error': re.sub(r'\s+', ' ', str(exc))})
    return json.dumps({**atelier.state(), 'result': result})
