"""Composes the scores of the labs, with the schools of the project and no model.

    python marketplace/labs/scores.py <directory>

Each file is what an atelier has before it weaves a night: a score whose dynamics are free to carry data.
music21 composes them here, so the browser does not need it.
"""
import json
from pathlib import Path
import sys

import mnemosyne
from mnemosyne.music.schools import SCHOOLS
from mnemosyne.weave import schools, surface

PLANS = Path(mnemosyne.__file__).parent/'music/schools/plans'
COUNT = 24


def main(out):
    out.mkdir(parents=True)
    names = [s for s in sorted(SCHOOLS) if (PLANS/f'{s}.json').exists()]
    made, seed = [], 0
    while len(made) < COUNT:
        seed += 1
        school = names[seed % len(names)]
        plan = {**json.loads((PLANS/f'{school}.json').read_text()), 'school': school, 'seed': seed}
        path = out/f'{len(made) + 1:02d}.musicxml'
        SCHOOLS[school].compose(plan, seed).write('musicxml', fp=path)
        root = schools.prepare(surface.read(path), school)
        size = schools.capacity(root)
        if not 230 <= size <= 1400 or path.stat().st_size > 400_000:
            path.unlink()
            continue
        surface.write(root, path)
        made.append({'file': path.name, 'school': school, 'bytes': size})
        print(path.name, school, size, path.stat().st_size)
    (out/'scores.json').write_text(json.dumps(made))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
