#!/usr/bin/env python3
"""Every school that composes without a model, from the plan to the recording, in the published studio image:

docker run --rm -v "$PWD/marketplace/tests:/t" ghcr.io/tym83/mnemosyne/studio:dev python /t/schools.py [school...]
"""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import time

import mnemosyne
from mnemosyne.music.composer_worker import execute
from mnemosyne.music.schools import SCHOOLS
from mnemosyne.weave import schools, surface

PLANS = Path(mnemosyne.__file__).parent/'music/schools/plans'
failed = 0
for name in sys.argv[1:] or sorted(SCHOOLS):
    started, work = time.monotonic(), Path(tempfile.mkdtemp())
    try:
        plan = {**json.loads((PLANS/f'{name}.json').read_text()), 'school': name, 'seed': 11, 'title': name}
        with contextlib.redirect_stdout(io.StringIO()):
            SCHOOLS[name].compose(plan, 11).write('musicxml', fp=work/'draft.musicxml')
            root = schools.unwoven(schools.prepare(surface.read(work/'draft.musicxml'), name), 1)
            surface.write(root, work/'woven.musicxml')
            execute({'action': 'woven', 'form': 'school', 'plan': plan, 'assignment': None,
                     'xml': (work/'woven.musicxml').read_text()}, work/'result')
        sound = max(p.stat().st_size for p in work.rglob('*.mp3'))
        print(f'ok   {name}: {sound // 1024} KiB of sound in {time.monotonic() - started:.0f} s', flush=True)
    except Exception as exc:
        failed += 1
        print(f'FAIL {name}: {type(exc).__name__}: {str(exc)[:300]}', flush=True)
sys.exit(bool(failed))
