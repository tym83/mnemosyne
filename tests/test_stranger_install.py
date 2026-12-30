"""What an installation by somebody without a model, keys at hand or the owner's registry relies on."""
import base64
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import MagicMock, patch

import yaml
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

from mnemosyne.music.render import reported_error
from mnemosyne.operator import worker
from mnemosyne.restore import recover_works
from mnemosyne.weave.keys import WritingKey

STATE = [{'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': 'shop'}},
         {'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'till', 'namespace': 'shop'},
          'data': {'open': 'until the last customer'}}]


class RehearsalTests(unittest.TestCase):
    def test_first_nights_carry_a_backup_that_the_owner_opens_and_are_not_repeated(self):
        owner = X25519PrivateKey.generate()
        key = WritingKey(X25519PrivateKey.generate(), owner.public_key())
        request = {'mode': 'chamber', 'atelier': 'first', 'render': False, 'inventory': []}
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            state, records = worker.rehearse(request, base, key, STATE, 25)
            self.assertEqual(state['night'], 25)
            self.assertEqual(json.loads((base/'rehearsal.json').read_text())['nights'], 25)
            self.assertTrue(any(r['kind'] == 'Opus' and r['spec'].get('files') for r in records))
            _, objects, _ = recover_works(base, owner)
            self.assertEqual({o['metadata']['name'] for o in objects}, {'shop', 'till'})
            before = sorted(p.name for p in base.iterdir())
            again, nothing = worker.rehearse(request, base, key, STATE, 25)
            self.assertEqual((again['night'], nothing), (25, []))
            self.assertEqual(sorted(p.name for p in base.iterdir()), before)

    def test_an_interrupted_rehearsal_goes_on_and_a_living_atelier_has_none(self):
        key = WritingKey(X25519PrivateKey.generate(), X25519PrivateKey.generate().public_key())
        request = {'mode': 'chamber', 'atelier': 'first', 'render': False, 'inventory': []}
        with tempfile.TemporaryDirectory() as tmp:
            base, real, lived = Path(tmp), worker.run, []

            def broken(*args, **kwargs):
                if len(lived) == 2:
                    raise RuntimeError('the node went away')
                lived.append(1)
                return real(*args, **kwargs)
            with patch.object(worker, 'run', broken), self.assertRaises(RuntimeError):
                worker.rehearse(request, base, key, STATE, 4)
            self.assertEqual(json.loads((base/'lineage.json').read_text())['night'], 2)
            self.assertEqual(worker.rehearse(request, base, key, STATE, 4)[0]['night'], 4)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'lineage.json').write_text('{}')
            self.assertEqual(worker.rehearse(request, Path(tmp), key, STATE, 4), (None, []))


class EngravingTests(unittest.TestCase):
    def test_a_remark_of_lilypond_on_its_own_code_is_not_a_failure(self):
        # From the log of a chamber night whose score.pdf was complete: a held chord with repeated dynamics.
        remark = 'score.ly:265:5: programming error: no broken bound\nscore.ly:265:5: continuing, cross fingers\n'
        self.assertFalse(reported_error(remark + 'Success: compilation successfully completed\n'))
        self.assertTrue(reported_error(remark + 'score.ly:3:1: error: syntax error, unexpected SYMBOL\n'))
        self.assertTrue(reported_error('fluidsynth: Failed to load SoundFont'))


class BudgetTests(unittest.TestCase):
    def test_critics_and_translators_stop_at_the_budget_too(self):
        from datetime import datetime, timezone
        from mnemosyne.operator import life as living
        for spent, asked in ((4., True), (5., False)):
            with tempfile.TemporaryDirectory() as tmp:
                life = living.Life({'atelier': 'a', 'inventory': [], 'budget': 5}, Path(tmp),
                                   X25519PrivateKey.generate(), None, 'ns')
                (Path(tmp)/'spend.jsonl').write_text(json.dumps(
                    {'at': datetime.now(timezone.utc).isoformat(), 'usd': spent}) + '\n')
                life.stop.wait = lambda *_: life.stop.set()
                with patch.object(life.life.reception, 'write_words') as words, patch.object(life.life, 'write_words'), \
                     patch.object(life, 'carry'), patch.object(life, 'save'), \
                     patch('mnemosyne.writing.memory.backfill'), patch('mnemosyne.lexicon.update'):
                    life.words()
                self.assertEqual(words.called, asked)


class EmptyGalleryTests(unittest.TestCase):
    def test_a_gallery_without_works_is_ready_and_says_so(self):
        import functools
        import http.server
        import threading
        import urllib.error
        import urllib.request
        from mnemosyne.gallery import Handler
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)/'current'
            server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(site)))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            url = f'http://127.0.0.1:{server.server_port}/'
            try:
                with urllib.request.urlopen(url) as page:
                    self.assertIn(b'is composing', page.read())
                with self.assertRaises(urllib.error.HTTPError):
                    urllib.request.urlopen(url + 'works.html')
                site.mkdir()
                (site/'index.html').write_text('the works')
                with urllib.request.urlopen(url) as page:
                    self.assertEqual(page.read(), b'the works')
            finally:
                server.shutdown()
                server.server_close()


class UninstallTests(unittest.TestCase):
    def test_a_life_belongs_to_the_controller_and_ends_with_it(self):
        from mnemosyne.operator import controller
        body = {'metadata': {'uid': 'uid-of-atelier', 'name': 'a-atelier', 'namespace': 'n', 'generation': 1},
                'spec': {'runtime': {'window': {'kind': 'continuous'}}}}
        apps = MagicMock()
        apps.read_namespaced_deployment.return_value = NS(metadata=NS(name='a-atelier-controller', uid='u1'))
        runtime = json.dumps({'pod': {'containers': [{'name': 'studio', 'image': 'i'}]}})
        with patch.object(controller, 'connect'), patch.object(controller.client, 'BatchV1Api'), \
             patch.object(controller.client, 'AppsV1Api', return_value=apps), \
             patch.object(controller.Path, 'read_text', return_value=runtime), \
             patch.dict('os.environ', {'MNEMO_RUNTIME': 'unused'}):
            controller.reconcile(body, NS(status={}))
        made = apps.replace_namespaced_deployment.call_args.args[2]
        self.assertEqual([(o['kind'], o['uid']) for o in made['metadata']['ownerReferences']], [('Deployment', 'u1')])

    def test_a_suspended_atelier_is_observed_so_that_a_new_order_gets_ready(self):
        from mnemosyne.operator import controller
        body = {'metadata': {'uid': 'uid-of-atelier', 'name': 'a-atelier', 'namespace': 'n', 'generation': 5},
                'spec': {'runtime': {'suspend': True, 'window': {'kind': 'always'}}}}
        batch, seen = MagicMock(), NS(status={'observedGeneration': 4})
        batch.list_namespaced_job.return_value = NS(items=[])
        with patch.object(controller, 'connect'), patch.object(controller.client, 'BatchV1Api', return_value=batch), \
             patch.object(controller.Path, 'read_text', return_value='{}'), \
             patch.dict('os.environ', {'MNEMO_RUNTIME': 'unused'}):
            controller.reconcile(body, seen)
        self.assertEqual(seen.status, {'observedGeneration': 5, 'phase': 'Suspended'})


@unittest.skipUnless(shutil.which('helm'), 'helm unavailable')
class ChartTests(unittest.TestCase):
    def render(self, **addon):
        values = {'addon': {'enabled': True, 'images': {
            'controller': {'digest': 'sha256:' + 'c' * 64}, 'studio': {'digest': 'sha256:' + 'd' * 64}},
            'key': {'generate': True, 'ownerPublic': '00' * 32}, **addon}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'values.yaml'
            path.write_text(yaml.safe_dump(values))
            p = subprocess.run(['helm', 'template', 'test', 'charts/mnemosyne', '-n', 'atelier', '-f', str(path)],
                               capture_output=True, text=True)
            if p.returncode:
                raise ValueError(p.stderr)
            docs = [d for d in yaml.safe_load_all(p.stdout) if d]
        runtime = next(d for d in docs if d['kind'] == 'ConfigMap' and 'runtime.json' in d['data'])
        return docs, json.loads(runtime['data']['runtime.json'])['pod']

    def test_a_generated_atelier_key_is_a_key_and_stays(self):
        docs, pod = self.render()
        secret = next(d for d in docs if d['kind'] == 'Secret')
        self.assertEqual(len(base64.b64decode(secret['data']['atelier.key'])), 32)
        self.assertEqual(secret['metadata']['annotations']['helm.sh/resource-policy'], 'keep')
        volume = next(v for v in pod['volumes'] if v['name'] == 'key')
        self.assertEqual(volume['secret']['secretName'], secret['metadata']['name'])
        docs, _ = self.render(key={'secretName': 'mine', 'generate': True, 'ownerPublic': '00' * 32})
        self.assertFalse([d for d in docs if d['kind'] == 'Secret'])

    def test_a_silent_chamber_runs_from_the_small_image(self):
        self.assertIn('d' * 64, self.render()[1]['containers'][0]['image'])
        self.assertIn('c' * 64, self.render(render=False)[1]['containers'][0]['image'])
        self.assertIn('d' * 64, self.render(render=False, mode='API')[1]['containers'][0]['image'])
        self.assertIn('d' * 64, self.render(render=False, window={'kind': 'continuous'})[1]['containers'][0]['image'])

    def test_type_definitions_can_be_left_out_of_backup_and_rights(self):
        kinds = {'kind': 'CustomResourceDefinition'}.items()
        for wanted in (True, False):
            docs, _ = self.render(includeCRDs=wanted)
            atelier = next(d for d in docs if d['kind'] == 'Atelier')
            inventory = atelier['spec']['runtime']['inventory']
            self.assertEqual(any(kinds <= i.items() for i in inventory), wanted)
            reader = [r for d in docs if d['kind'] == 'ClusterRole' for rule in d['rules'] for r in rule.get('resources', [])]
            self.assertEqual('customresourcedefinitions' in reader, wanted)
            self.assertIn('deployments', reader)

    def test_rehearsal_is_for_the_chamber_and_samples_are_asked_for(self):
        def names(pod):
            return {e['name'] for e in pod['containers'][0]['env']}
        self.assertNotIn('MNEMO_REHEARSAL_NIGHTS', names(self.render()[1]))
        self.assertIn('MNEMO_REHEARSAL_NIGHTS', names(self.render(rehearsalNights=30)[1]))
        self.assertNotIn('MNEMO_REHEARSAL_NIGHTS', names(self.render(rehearsalNights=30, mode='API')[1]))
        self.assertNotIn('initContainers', self.render()[1])
        pod = self.render(samples={'download': True})[1]
        self.assertEqual(pod['initContainers'][0]['command'][-1], '/works/samples/native')
        self.assertIn('MNEMO_NATIVE_BANK', names(pod))


if __name__ == '__main__':
    unittest.main()
