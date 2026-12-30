# What the images contain

The images `ghcr.io/tym83/mnemosyne/controller`, `studio` and `site` contain
Mnemosyne itself, under the [Apache License 2.0](../../LICENSE), and the works of
others listed here. In the first two images the licence texts are in
`/opt/licenses`, with a table of all Python packages in
`/opt/licenses/python/packages.tsv`. Debian keeps the licences of its packages in
`/usr/share/doc`.

## controller

| What | Licence | Source |
| --- | --- | --- |
| Python 3.12 and Debian 12 | PSF-2.0; Debian packages under their own licences | the image `python:3.12-slim-bookworm` |
| Python packages from `uv.lock` | MIT, BSD, Apache-2.0, PSF, MPL-2.0 (certifi) and others, by package in `packages.tsv` | PyPI |
| Texts of Chekhov, Gogol, Leskov and Éluard in `atlas/literature` | public domain | named in the files |

music21 comes without its corpus. The corpus is a collection of scores encoded by
many people, and some of those encodings may not be used commercially.
Mnemosyne never opens it.

## studio

The studio is the controller with the programs and instruments that turn a score
into pages and sound:

| What | Licence | Source |
| --- | --- | --- |
| LilyPond | GPL-3.0-or-later | Debian package `lilypond` |
| FluidSynth | LGPL-2.1-or-later | Debian package `fluidsynth` |
| FFmpeg | GPL-2.0-or-later, as Debian builds it | Debian package `ffmpeg` |
| Poppler | GPL-2.0-or-later | Debian package `poppler-utils` |
| sfizz 1.2.3 | BSD-2-Clause | [sfztools/sfizz](https://github.com/sfztools/sfizz) |
| FluidR3 GM, a sound bank | MIT | Debian package `fluid-soundfont-gm` |
| Instruments of VSCO 2 Community Edition, converted into a sound bank | CC0-1.0 | [sgossner/VSCO-2-CE](https://github.com/sgossner/VSCO-2-CE) |

The source code of the Debian packages is available from Debian with
`apt-get source`.

The instruments of the orchestra are not in the image. The orchestral works of an
atelier with a model play on Sonatina Symphonic Orchestra. It is published under
the Creative Commons Sampling Plus 1.0 licence, and its authors note that the
origin of some samples is unknown. An atelier can download it from its source
into its own volume: `addon.samples.download` in the chart, `orchestraSamples` in
Cozystack. The same download brings a guitar and an accordion (CC0), a dan tranh
from VCSL (CC0) and the acoustics of a concert hall from OpenAIR (CC-BY-4.0).
Without it orchestral works are scores without a recording. Everything composed
without a model plays on the instruments in the image.

## site

| What | Licence | Source |
| --- | --- | --- |
| nginx and Alpine Linux | BSD-2-Clause; Alpine packages under their own licences | the image `nginxinc/nginx-unprivileged` |
| Pyodide 314.0.8, with CPython 3.14 | MPL-2.0; PSF-2.0 | [pyodide/pyodide](https://github.com/pyodide/pyodide) |
| cryptography, cffi, pycparser, six, PyYAML, python-zstandard | Apache-2.0 or BSD-3-Clause; MIT; BSD-3-Clause; MIT; MIT; BSD-3-Clause | the Pyodide distribution |

## What a gallery loads

The pages of an atelier's gallery load their typefaces from Google Fonts, and the
player and the notation from `cdn.jsdelivr.net`, in the browser of the visitor.
They are not in the images.
