#!/usr/bin/env python3
"""Create a person: data/people/P####.yaml plus a narrative stub people/P####-slug.md.

    newperson.py new jane-doe "Jane" "Doe" F ["one-line summary"] [--child-of F0019] [--spouse-in F0020]
                 [--living | --deceased]

Say --living or --deceased if you know. Without either, the person is "unknown" and is treated as
living on the website unless the dates rule it out.

"new" takes the next free P number; give a number such as P0533 to choose it yourself. A family
id that does not exist yet is created.

Facts go in as assertions in the source file that proves them (see data/SCHEMA.md), not here.
"""
import argparse, datetime, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('pid')
ap.add_argument('slug')
ap.add_argument('given')
ap.add_argument('surname')
ap.add_argument('sex', choices=['M', 'F', 'U'])
ap.add_argument('summary', nargs='?', default='')
ap.add_argument('--child-of', help='family id to add this person to as a child')
ap.add_argument('--spouse-in', help='family id to add this person to as husband/wife')
state = ap.add_mutually_exclusive_group()
state.add_argument('--living', action='store_true')
state.add_argument('--deceased', action='store_true')
a = ap.parse_args()
if a.pid == 'new':
    a.pid = archive.next_id('P')
for value, shape in ((a.pid, r'P\d{4}'), (a.child_of, r'F\d{4}'), (a.spouse_in, r'F\d{4}'), (a.slug, r'[a-z0-9-]+')):
    if value and not re.fullmatch(shape, value):
        sys.exit(f'{value!r} does not have the right shape ({shape})')

data = f'data/people/{a.pid}.yaml'
if os.path.exists(data):
    sys.exit(f'{data} already exists')
now_iso = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
rec = {'id': a.pid, 'given': a.given, 'surname': a.surname, 'sex': a.sex, 'living': True if a.living else False if a.deceased else 'unknown',
       'created': now_iso, 'updated': now_iso}
open(data, 'w', encoding='utf-8').write(archive.dump(rec))
open(f'people/{a.pid}-{a.slug}.md', 'w', encoding='utf-8').write(
    f'# {a.given} {a.surname}\n\n{a.summary + chr(10) * 2 if a.summary else ""}## Timeline\n')

for fid, role in ((a.child_of, 'child'), (a.spouse_in, 'spouse')):
    if not fid:
        continue
    path = f'data/families/{fid}.yaml'
    fam = archive.read_yaml(path) if os.path.exists(path) else {'id': fid, 'husband': None, 'wife': None,
                                                                 'children': [], 'sources': []}
    if role == 'child':
        fam.setdefault('children', [])
        if a.pid not in fam['children']:
            fam['children'].append(a.pid)
    else:
        slot = 'wife' if a.sex == 'F' else 'husband'
        if fam.get(slot) and fam[slot] != a.pid:
            sys.exit(f'{fid} already has {slot} {fam[slot]}')
        fam[slot] = a.pid
    open(path, 'w', encoding='utf-8').write(archive.dump(fam))
print(f'created {data} and people/{a.pid}-{a.slug}.md')
