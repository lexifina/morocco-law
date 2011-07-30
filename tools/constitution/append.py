"""Add the Arabic text of the Constitution of the Kingdom of Morocco (2011) to constitution/ar/.

Run from the repository root, with standard-library Python 3.10 or later:

    python -X utf8 tools/constitution/append.py --src DIR            # fetch, write, check
    python -X utf8 tools/constitution/append.py --src DIR --commit   # ... and commit

What it does:

1. Fetches the Arabic text of the Constitution as the Constitute Project publishes it (SOURCE; the Arabic text is
   the one published in the Bulletin officiel n° 5964 bis of 30 July 2011, in Arabic, the authoritative version)
   into DIR (unless already there). The official copies reachable from here are page scans without a text layer.
2. Takes the page's headings (`<h2>`, `<h3>`) and paragraphs (`<p class="content">`) in order, leaving out the
   publisher's topic labels (`<div class="section-topic">`) and the title headings (الباب), as the French text in
   constitution/ does, and writes constitution/ar/preambule.md (`# تصدير`) and one file per article
   (art-001.md ... art-180.md, `# الفصل N`, then one line per paragraph).
3. Checks that there are 180 articles numbered in order and that the files, read in order, hold every paragraph of
   the page between the preamble and the end of Article 180, character for character after whitespace
   normalisation, and prints "N/N match".
4. --commit: one commit authored by the Dahir n° 1-11-91 (as the French text), dated noon on 30 July 2011
   (Morocco time), committer Lexifina dated now (never earlier than HEAD's committer date), `Kind: constitution`.
"""
import argparse
import datetime as dt
import hashlib
import html
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

SOURCE = 'https://www.constituteproject.org/constitution/Morocco_2011?lang=ar'
OUT = Path('constitution') / 'ar'


def clean(s):
    s = re.sub(r'<br\s*/?>', ' ', s)
    s = html.unescape(re.sub(r'<[^>]+>', '', s))
    return re.sub(r'\s+', ' ', s).strip()


def parse(page):
    page = re.sub(r'(?s)<div class="section-topic">.*?</div>', '', page)
    items = [(m.group(1), clean(m.group(2))) for m in
             re.finditer(r'(?s)<(h[23]|p class="content")[^>]*>(.*?)</(?:h[23]|p)>', page)]
    files, cur, order = {}, None, []
    for kind, text in items:
        if kind in ('h2', 'h3'):
            m = re.match(r'الفصل (\d+)$', text)
            if text == 'تصدير':
                cur = 'preambule.md'; files[cur] = ['# تصدير']; order.append(cur)
            elif m:
                cur = 'art-%03d.md' % int(m.group(1)); files[cur] = ['# ' + text]; order.append(cur)
            else:
                cur = None if cur is None or text.startswith('الباب') else cur
            continue
        if cur and text:
            files[cur].append(text)
    paras = [t for k, t in items if k not in ('h2', 'h3') and t]
    return files, order, paras


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    src = Path(a.src); src.mkdir(parents=True, exist_ok=True)
    f = src / 'Morocco_2011_ar.html'
    if not f.exists():
        req = urllib.request.Request(SOURCE, headers={'User-Agent': 'Mozilla/5.0'})
        f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    raw = f.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    files, order, paras = parse(raw.decode('utf-8'))
    arts = [int(k[4:7]) for k in order if k.startswith('art-')]
    if arts != list(range(1, 181)) or order[0] != 'preambule.md':
        sys.exit('articles missing or out of order: %s' % arts[:5])
    OUT.mkdir(parents=True, exist_ok=True)
    held = []
    for k in order:
        (OUT / k).write_text('\n'.join(files[k]) + '\n', encoding='utf-8', newline='\n')
        held += files[k][1:]
    # the page's paragraphs from the preamble to the end of Article 180 must be exactly the files' lines
    first = paras.index(files['preambule.md'][1])
    last = paras.index(files['art-180.md'][-1])
    want = paras[first:last + 1]
    ok = sum(1 for x, y in zip(want, held) if x == y) if len(want) == len(held) else 0
    print('%d/%d match (%d articles + preamble); sha256 %s' % (ok, len(want), len(arts), sha[:16]))
    if ok != len(want):
        sys.exit('mismatch')
    readme = OUT / 'README.md'
    readme.write_text(
        '# دستور المملكة المغربية (2011) — النص العربي\n\n'
        'Arabic text of the Constitution of the Kingdom of Morocco of 2011, the authoritative version published in the '
        'Bulletin officiel n° 5964 bis of 30 July 2011 (Dahir n° 1-11-91 of 29 July 2011); the French text in '
        '`constitution/` is the Bulletin officiel translation. Unamended since.\n\n'
        '- Preamble (تصدير, an integral part of the Constitution) and 180 articles (الفصل), one file each.\n'
        '- Source: Constitute Project, Arabic text, <%s> (retrieved %s; sha256 `%s`). The official copies reachable '
        'from here are page scans without a text layer.\n'
        '- Reproduce: `python -X utf8 tools/constitution/append.py --src DIR`\n'
        % (SOURCE, dt.date.today().isoformat(), sha), encoding='utf-8', newline='\n')
    if not a.commit:
        return
    head_cd = int(subprocess.check_output(['git', 'log', '-1', '--format=%ct'], text=True).strip())
    now = max(int(dt.datetime.now(dt.timezone.utc).timestamp()), head_cd)
    msg = ('Constitution: Arabic text (authoritative version)\n\n'
           'The Arabic text of the 2011 Constitution, published in the Bulletin officiel n° 5964 bis of\n'
           '30 July 2011: the preamble and 180 articles, one file each, in constitution/ar/. Text from the\n'
           'Constitute Project (the official copies reachable are page scans without a text layer); every\n'
           'paragraph checked against the source page (%d/%d).\n\n'
           'In-force: 2011-07-30\n'
           'Source: %s\n'
           'Source-sha256: %s\n'
           'Kind: constitution\n' % (ok, len(want), SOURCE, sha))
    env = dict(os.environ, GIT_AUTHOR_NAME='Dahir n° 1-11-91', GIT_AUTHOR_EMAIL='dahir-1-11-91@justice.gov.ma.invalid',
               GIT_AUTHOR_DATE='2011-07-30T12:00:00+01:00', GIT_COMMITTER_NAME='Lexifina',
               GIT_COMMITTER_EMAIL='morocco-law@lexifina.com', GIT_COMMITTER_DATE='@%d +0000' % now)
    subprocess.run(['git', 'add', str(OUT).replace(os.sep, '/'), 'tools/constitution/append.py'], check=True)
    subprocess.run(['git', '-c', 'user.name=Lexifina', '-c', 'user.email=morocco-law@lexifina.com',
                    '-c', 'core.autocrlf=false', 'commit', '-q', '-F', '-'], input=msg, text=True, env=env, check=True)
    print(subprocess.check_output(['git', 'log', '-1', '--format=%H %an|%ad|%cd'], text=True).strip())


if __name__ == '__main__':
    main()
