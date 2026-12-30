#!/usr/bin/env bash
# Builds the handbook and the browser labs into one directory of static files:
#
#   marketplace/labs/build.sh <directory>
#
# The labs run the project's own modules in Pyodide, CPython compiled to
# WebAssembly. It needs a python with the project's dependencies.
set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
out=${1:?usage: build.sh <directory>}
[ ! -e "$out" ] || { echo "$out exists already" >&2; exit 1; }
export PYTHONPATH="$root/src"

python "$root/marketplace/site/handbook.py" "$root" "$out"
mkdir -p "$out/labs/pyodide"
out=$(cd "$out" && pwd)
cp "$root"/marketplace/labs/web/* "$root/marketplace/labs/engine.py" "$out/labs/"
cp "$root/marketplace/repos/mnemosyne/packages/apps/mnemosyne-lab/logos/mnemosyne-lab.svg" "$out/labs/logo.svg"
python "$root/marketplace/labs/scores.py" "$out/labs/scores"

python - "$root" "$out/labs" <<'PY'
import hashlib, json, pathlib, shutil, sys, urllib.request, zipfile
root, labs = map(pathlib.Path, sys.argv[1:])
VERSION = '314.0.8'
LOCK = '5dc2fc119108bc148c7457dc86e7675b5c87e1cafd420b9c34c1eaef7b36c010'
CORE = json.loads((root/'marketplace/labs/pyodide.json').read_text())
base = f'https://cdn.jsdelivr.net/pyodide/v{VERSION}/full/'
def get(name, digest):
    data = urllib.request.urlopen(base + name, timeout=120).read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f'{name} is not the file that was pinned')
    (labs/'pyodide'/name).write_bytes(data)
    return data
lock = json.loads(get('pyodide-lock.json', LOCK))
for name, digest in CORE.items():
    get(name, digest)
wanted, done = ['cryptography', 'pyyaml', 'zstandard'], set()
while wanted:
    package = lock['packages'][wanted.pop()]
    if package['name'] not in done:
        done.add(package['name'])
        get(package['file_name'], package['sha256'])
        wanted += package['depends']
# What the labs import of the project, and nothing that needs music21.
with zipfile.ZipFile(labs/'mnemosyne.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    package = root/'src/mnemosyne'
    for path in [package/'__init__.py', package/'atelier.py', package/'restore.py', *(package/'state').rglob('*.py'), *(package/'weave').rglob('*.py')]:
        z.write(path, path.relative_to(root/'src'))
    for path in sorted((labs/'scores').iterdir()):
        z.write(path, path.relative_to(labs))
    z.write(labs/'engine.py', 'engine.py')
shutil.rmtree(labs/'scores')
(labs/'engine.py').unlink()
PY

# The engine with what the browser gets, and no other module of the project.
bundle=$(mktemp -d)
python -m zipfile -e "$out/labs/mnemosyne.zip" "$bundle"
PYTHONPATH="$bundle" python "$root/marketplace/labs/test_engine.py" "$bundle/scores"
du -sh "$out"
