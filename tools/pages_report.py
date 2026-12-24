#!/usr/bin/env python3
"""Build PAGES.md, a readable view of log/pages-visited.csv."""
import csv, re
from collections import Counter, defaultdict

CANON = [
    (r'ancestry', 'Ancestry.com'),
    (r'familysearch', 'FamilySearch'),
    (r'antenati', 'Antenati (Italian State Archives)'),
    (r'newspapers\.com', 'Newspapers.com'),
    (r'find ?a ?grave', 'Find a Grave'),
    (r'nyc historical|dorisarchive', 'NYC Historical Vital Records'),
    (r'funeral', 'Funeral home websites'),
    (r'authored|family knowledge|told to', 'Family knowledge (no page)'),
    (r'wikipedia', 'Wikipedia'),
    (r'web search|google', 'Web search'),
]

def canon(site):
    low = (site or '').lower()
    for pat, name in CANON:
        if re.search(pat, low):
            return name
    return site or '(not recorded)'

rows = list(csv.DictReader(open('log/pages-visited.csv')))
for r in rows:
    r['site'] = canon(r['site'])
by_site = defaultdict(Counter)
for r in rows:
    by_site[r['site']][r['outcome']] += 1

neg = [r for r in rows if r['outcome'] in
       ('NOT FOUND','BLOCKED','INCONCLUSIVE','REJECTED','RETRACTED','CORRECTED')]

out = []
out.append('# Pages visited\n')
out.append('A running log of every repository, collection and page this research has looked at,\n'
           '**including the ones that held nothing**. A negative result is a result: it stops the\n'
           'next person repeating the search, and it is half of what tells you a record does not\n'
           'exist rather than merely not having been found yet.\n')
out.append('The machine-readable log is [log/pages-visited.csv](log/pages-visited.csv). This file\n'
           'is generated from it by `python3 tools/pages_report.py` - do not edit it by hand.\n')
tot = Counter(r['outcome'] for r in rows)
out.append('## Totals\n')
out.append('| Outcome | Pages | Meaning |')
out.append('| --- | --- | --- |')
meaning = {
 'FOUND': 'evidence was taken from the page and is cited in a source file',
 'NOT FOUND': 'searched properly, the record was not there',
 'INCONCLUSIVE': 'candidates found, none that could be accepted or ruled out',
 'BLOCKED': 'could not be read at all - sign-in, bot check, or network policy',
 'REJECTED': 'a tempting match examined and shown to be another family',
 'RETRACTED': 'a conclusion this research had drawn and later withdrew',
 'CORRECTED': 'a reading or inference revised after re-examination',
}
for k, v in tot.most_common():
    out.append(f'| {k} | {v} | {meaning.get(k,"")} |')
out.append(f'\n**{len(rows)} pages logged in total.**\n')

out.append('## By repository\n')
out.append('| Repository | Found | Nothing there | Blocked | Other |')
out.append('| --- | --- | --- | --- | --- |')
for site, c in sorted(by_site.items(), key=lambda x: -sum(x[1].values())):
    other = sum(v for k, v in c.items()
                if k not in ('FOUND','NOT FOUND','BLOCKED'))
    out.append(f"| {site} | {c['FOUND']} | {c['NOT FOUND']} | {c['BLOCKED']} | {other or ''} |")

out.append('\n## Everywhere we looked and found nothing\n')
out.append('This is the part worth reading before starting a new search.\n')
out.append('| Date | Repository | What was sought | Outcome | What happened |')
out.append('| --- | --- | --- | --- | --- |')
for r in sorted(neg, key=lambda x: (x['date'] or '9999')):
    detail = (r['detail'] or '').replace('|', '/')
    if len(detail) > 260:
        detail = detail[:257] + '...'
    sought = (r['sought'] or '').replace('|', '/')
    link = f"[{sought}]({r['url']})" if r['url'] else sought
    out.append(f"| {r['date']} | {r['site']} | {link} | **{r['outcome']}** | {detail} |")

open('PAGES.md','w').write('\n'.join(out) + '\n')
print('PAGES.md:', len(rows), 'rows,', len(neg), 'negative')
