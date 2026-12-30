#!/usr/bin/env python3
"""Makes the handbook: the documents of the repository as a site.

    handbook.py <root of the repository> <output directory>

A link from one document to another leads to its page, a link to any other file of the repository leads to
GitHub, and a link to a file that does not exist stops the build.
"""
import html
from html.parser import HTMLParser
from pathlib import Path
import posixpath
import re
import shutil
import sys

import markdown

BLOB = 'https://github.com/tym83/mnemosyne/blob/main/'
PAGES = [
    ('index.html', 'Overview', 'README.md'),
    ('install.html', 'Install', 'INSTALL.md'),
    ('restore.html', 'Restore', 'src/mnemosyne/RESTORE.md'),
    ('chart.html', 'The Helm chart', 'charts/mnemosyne/README.md'),
    ('state.html', 'Cluster state and frames', 'src/mnemosyne/state/README.md'),
    ('weave.html', 'Weaving into scores', 'src/mnemosyne/weave/README.md'),
    ('codecs.html', 'Codecs that stay readable', 'src/mnemosyne/weave/codecs/README.md'),
    ('lineage.html', 'Lives of the creators', 'src/mnemosyne/LINEAGE.md'),
    ('climate.html', 'Climate', 'src/mnemosyne/CLIMATE.md'),
    ('licences.html', 'What the images contain', 'marketplace/images/THIRD_PARTY.md'),
]
OF = {source: page for page, _, source in PAGES}


def link(target, source, root):
    if re.match(r'[a-z]+:|#', target):
        return target
    path, _, fragment = target.partition('#')
    path = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
    if not (root/path).exists():
        raise SystemExit(f'{source} links to {target}, which does not exist')
    return OF.get(path, BLOB + path) + (f'#{fragment}' if fragment else '')


def slug(text, separator):
    """The anchors that GitHub makes, because the documents link to those."""
    return re.sub(r'[^\w\- ]', '', text.lower()).strip().replace(' ', separator)


def page(root, name, title, source):
    text = (root/source).read_text(encoding='utf-8')
    text = re.sub(r'^\[Русская версия\]\(.*\)\n', '', text, flags=re.M)
    md = markdown.Markdown(extensions=['extra', 'sane_lists', 'toc'],
                           extension_configs={'toc': {'slugify': slug}})
    body = md.convert(text)
    body = re.sub(r'(<a href=")([^"]+)"', lambda m: m.group(1) + html.escape(link(html.unescape(m.group(2)), source, root)) + '"', body)
    headings = [h for t in md.toc_tokens for h in ([t] if t['level'] > 1 else t['children'])]
    nav = ''.join(f'<li><a href="{p}"{" aria-current=page" if p == name else ""}>{html.escape(t)}</a></li>' for p, t, _ in PAGES)
    toc = ''.join(f'<li><a href="#{h["id"]}">{h["name"]}</a></li>' for h in headings)
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · Mnemosyne handbook</title>
<link rel="icon" href="logo.svg">
<link rel="stylesheet" href="handbook.css">
</head>
<body>
<a class="skip" href="#text">Skip to the text</a>
<header>
<nav aria-label="Handbook"><ul>{nav}<li><a href="../labs/">Labs</a></li></ul></nav>
{f'<details><summary>On this page</summary><ul>{toc}</ul></details>' if len(headings) > 1 else ''}
</header>
<main id="text">
{body}
</main>
</body>
</html>
'''


class Anchors(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids, self.links = set(), []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.ids.add(attrs.get('id'))
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])


def main(root, out):
    out = out/'handbook'
    out.mkdir(parents=True)
    pages = {name: page(root, name, title, source) for name, title, source in PAGES}
    anchors = {name: Anchors(text) for name, text in pages.items()}
    for name, parsed in anchors.items():
        for target in parsed.links:
            to, _, fragment = target.partition('#')
            if fragment and ':' not in to and fragment not in anchors.get(to or name, parsed).ids:
                raise SystemExit(f'{name} links to {target}, and there is no such heading')
        (out/name).write_text(pages[name], encoding='utf-8')
    here = Path(__file__).parent
    shutil.copy(here/'handbook.css', out)
    shutil.copy(here/'index.html', out.parent)
    shutil.copy(root/'marketplace/repos/mnemosyne/packages/apps/mnemosyne-handbook/logos/mnemosyne-handbook.svg', out/'logo.svg')
    print(f'{len(pages)} pages')


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
