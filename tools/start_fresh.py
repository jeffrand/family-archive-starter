#!/usr/bin/env python3
"""Put the invented example family aside and start your own archive with one person: you.

    python3 tools/start_fresh.py Jane Doe F --living --site-name "The Doe Family" --tagline "Doe · Roe"

The example moves to examples/alder-family/, where you can still read it and the tests still use
it. Your own first person becomes P0001. If the archive already holds records that are not part of
the example, nothing is changed.
"""
import argparse, glob, os, re, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import archive  # noqa: E402

DEST = 'examples/alder-family'
LAST = {'P': 14, 'F': 6, 'S': 19, 'Q': 2, 'PR': 1, 'A': 1}      # highest example id of each kind
FOLDERS = ('data/people', 'data/families', 'data/sources', 'people', 'families', 'sources', 'questions',
           'proofs', 'media', 'media/photos')
WORKING = ('RESEARCH_QUEUE.md', 'RECORDS_REQUESTS.md', 'log/pages-visited.csv', 'log/research-log.csv')
GENERATED = ('MEDIA.md', 'BURIALS.md', 'PAGES.md', 'articles/STATUS.md')

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('given', help='your given name(s)')
ap.add_argument('surname')
ap.add_argument('sex', choices=['M', 'F', 'U'])
ap.add_argument('--living', action='store_true', help='mark this person living')
ap.add_argument('--site-name', default='Family Archive')
ap.add_argument('--tagline', default='')
a = ap.parse_args()

if not archive.config()['example_data']:
    sys.exit('The example family has already been put aside (example_data is false in archive.yaml). Nothing changed.')
if os.path.exists(DEST):
    sys.exit(f'{DEST} already exists. Nothing changed.')

files, mine = [], []
for folder in FOLDERS:
    files += [f for f in glob.glob(folder + '/*') if os.path.isfile(f)]
files += glob.glob('articles/A[0-9]*.md')
for f in files:
    m = re.match(r'(PR|[PFSQA])(\d{4})\b', os.path.basename(f))
    if not m or not 1 <= int(m.group(2)) <= LAST[m.group(1)]:
        mine.append(f)
if mine:
    sys.exit('These files are not part of the example, so nothing was changed:\n  ' + '\n  '.join(sorted(mine))
             + '\nMove them out of the way, run this again, then put them back.')

for f in files + [w for w in WORKING if os.path.exists(w)]:
    os.makedirs(os.path.dirname(os.path.join(DEST, f)), exist_ok=True)
    shutil.move(f, os.path.join(DEST, f))
shutil.copy('archive.yaml', os.path.join(DEST, 'archive.yaml'))
for f in GENERATED:
    if os.path.exists(f):
        os.remove(f)
for w in WORKING:
    shutil.copy(os.path.join('templates', os.path.basename(w)), w)

quote = lambda s: "'" + s.replace("'", "''") + "'"
text = open('archive.yaml', encoding='utf-8').read()
for key, value in (('site_name', quote(a.site_name)), ('tagline', quote(a.tagline)), ('start_person', 'P0001'),
                   ('example_data', 'false')):
    text = re.sub(rf'^{key}:.*$', lambda _: f'{key}: {value}', text, flags=re.M)
open('archive.yaml', 'w', encoding='utf-8').write(text)

for folder in FOLDERS:
    os.makedirs(folder, exist_ok=True)
    open(os.path.join(folder, '.gitkeep'), 'w').close()
slug = re.sub(r'[^a-z0-9]+', '-', archive.plain_ascii(f'{a.given} {a.surname}').lower()).strip('-') or 'me'
cmd = [sys.executable, os.path.join(here, 'newperson.py'), 'P0001', slug, a.given, a.surname, a.sex]
subprocess.run(cmd + (['--living'] if a.living else []), check=True)
subprocess.run([sys.executable, os.path.join(here, 'update.py')], check=True)
print(f'\nThe example is in {DEST}. You are P0001. Next: docs/GETTING_STARTED.md, step 4.')
