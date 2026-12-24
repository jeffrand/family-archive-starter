#!/usr/bin/env python3
"""Export the archive to GEDCOM 7 and SQLite.

    python3 tools/export.py                  # writes exports/family.ged and exports/genealogy.sqlite
    python3 tools/export.py --gedcom-only

exports/family.ged (FamilySearch GEDCOM 7.0) loads into Ancestry, FamilySearch, Gramps,
RootsMagic and most other genealogy programs. Every person, family, source and assertion is
included, with each event citing its sources. Everyone is included, living people too.

exports/genealogy.sqlite is for ad-hoc questions, e.g.
    sqlite3 exports/genealogy.sqlite "select p.given, p.surname, a.date, a.value
      from assertions a join assertion_persons ap on ap.assertion=a.id
      join people p on p.id=ap.person where a.place like '%Ohio%'"
It is rebuilt from data/ each time and is not committed.
"""
import argparse, datetime, json, os, re, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive  # noqa: E402

MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
TAG = {'birth': 'BIRT', 'baptism': 'BAPM', 'death': 'DEAT', 'burial': 'BURI', 'census': 'CENS',
       'residence': 'RESI', 'immigration': 'IMMI', 'emigration': 'EMIG', 'naturalization': 'NATU',
       'education': 'EDUC', 'occupation': 'OCCU', 'religion': 'RELI', 'property': 'PROP'}
PAYLOAD = {'EDUC', 'OCCU', 'RELI', 'PROP'}   # attributes whose line carries text


def plain(s):
    s = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', str(s or ''))
    s = re.sub(r'[*_`]{1,2}([^*_`]+)[*_`]{1,2}', r'\1', s)
    return s.strip()


def one(d):
    y = int(d[:4])
    if len(d) >= 10 and d[4] == '-' and d[7] == '-':
        return f'{int(d[8:10])} {MON[int(d[5:7]) - 1]} {y}'
    if len(d) >= 7 and d[4] == '-' and d[5:7].isdigit() and 1 <= int(d[5:7]) <= 12:
        return f'{MON[int(d[5:7]) - 1]} {y}'
    return str(y)


def ged_date(s):
    """(DATE value or None, PHRASE or None) from the archive's free-form dates."""
    s = str(s or '').strip()
    if not s:
        return None, None
    iso = r'(\d{4}(?:-\d{2}(?:-\d{2})?)?)'
    m = re.fullmatch(iso, s)
    if m:
        return one(m.group(1)), None
    m = re.fullmatch(r'(?:abt\.?|about|c\.|ca\.?|circa|~)\s*' + iso, s, re.I)
    if m:
        return 'ABT ' + one(m.group(1)), None
    m = re.fullmatch(r'(?:bef\.?|before|by)\s*' + iso, s, re.I)
    if m:
        return 'BEF ' + one(m.group(1)), None
    m = re.fullmatch(r'(?:aft\.?|after)\s*' + iso, s, re.I)
    if m:
        return 'AFT ' + one(m.group(1)), None
    m = re.fullmatch(r'(\d{4})\s*[-\u2013/]\s*(\d{4})', s)
    if m:
        return f'BET {m.group(1)} AND {m.group(2)}', None
    m = re.search(r'\b(1[5-9]\d\d|20\d\d)\b', s)
    if m:
        return 'ABT ' + m.group(1), s
    return None, s


class Ged:
    def __init__(self):
        self.lines = []

    def add(self, level, tag, value=None, xref=None):
        head = f'{level} ' + (f'@{xref}@ ' if xref else '') + tag
        if value is None or value == '':
            self.lines.append(head)
            return
        parts = str(value).replace('\r', '').split('\n')
        first = parts[0]
        self.lines.append(head + ' ' + ('@' + first if first.startswith('@') and not re.fullmatch(r'@[A-Z0-9_]+@', first) else first))
        for p in parts[1:]:
            self.lines.append(f'{level + 1} CONT {"@" + p if p.startswith("@") else p}'.rstrip())


def event(g, level, tag, a, srcs, typ=None):
    payload = plain(a.get('value') or a.get('as_recorded') or '') if tag in PAYLOAD else None
    g.add(level, tag, payload or ('' if tag != 'EVEN' else None))
    if tag == 'EVEN':
        g.add(level + 1, 'TYPE', typ or str(a.get('type') or 'event').capitalize())
    d, phrase = ged_date(a.get('date'))
    if d:
        g.add(level + 1, 'DATE', d)
        if phrase:
            g.add(level + 2, 'PHRASE', phrase)
    place = plain(a.get('place') or '')
    if place:
        g.add(level + 1, 'PLAC', place)
    note = plain(a.get('value') or '')
    if note and tag not in PAYLOAD:
        g.add(level + 1, 'NOTE', note)
    if a.get('as_recorded'):
        g.add(level + 1, 'NOTE', 'As recorded: ' + plain(a['as_recorded']))
    for s in a.get('_sources') or archive.ids_in(a.get('sources')):
        if s in srcs:
            g.add(level + 1, 'SOUR', f'@{s}@')
            if a.get('id'):
                g.add(level + 2, 'PAGE', f'assertion {a["id"]}')
            q = {'proven': '3', 'probable': '2', 'candidate': '1', 'family-knowledge': '1', 'conflict': '0'}.get(
                str(a.get('confidence') or ''))
            if q:
                g.add(level + 2, 'QUAY', q)


def gedcom(people, fams, srcs, asr):
    g = Ged()
    g.add(0, 'HEAD')
    g.add(1, 'GEDC')
    g.add(2, 'VERS', '7.0')
    g.add(1, 'SOUR', 'FAMILY_GENEALOGY')
    g.add(2, 'NAME', 'family-genealogy archive (tools/export.py)')
    g.add(1, 'DATE', one(datetime.date.today().isoformat()))
    by_person = {}
    for a in asr:
        for p in archive.persons_of(a):
            by_person.setdefault(p, []).append(a)
    for pid, d in sorted(people.items()):
        g.add(0, 'INDI', xref=pid)
        given = plain(d.get('given'))
        sur = plain(re.sub(r'\s*\(.*?\)', '', str(d.get('surname') or '')))
        g.add(1, 'NAME', f'{given} /{sur}/' + (f' {d["suffix"]}' if d.get('suffix') else ''))
        if given:
            g.add(2, 'GIVN', given)
        if sur:
            g.add(2, 'SURN', sur)
        if d.get('suffix'):
            g.add(2, 'NSFX', str(d['suffix']))
        if d.get('married_surname'):
            g.add(1, 'NAME', f'{given} /{plain(d["married_surname"])}/')
            g.add(2, 'TYPE', 'MARRIED')
        for alt in (d.get('alt_surnames') or []):
            g.add(1, 'NAME', f'{given} /{plain(alt)}/')
            g.add(2, 'TYPE', 'AKA')
        if d.get('also_known_as'):
            g.add(1, 'NAME', plain(d['also_known_as']))
            g.add(2, 'TYPE', 'AKA')
        g.add(1, 'SEX', str(d.get('sex') or 'U')[:1].upper() if str(d.get('sex') or 'U')[:1].upper() in 'MFU' else 'U')
        concluded = {}
        for ev in ('birth', 'death', 'burial'):
            e = d.get(ev)
            if isinstance(e, dict) and (e.get('date') or e.get('place') or e.get('cemetery')):
                place = ', '.join(x for x in (plain(e.get('cemetery')), plain(e.get('place'))) if x)
                event(g, 1, TAG[ev], {'date': e.get('date'), 'place': place, 'value': e.get('note'),
                                      'confidence': e.get('confidence'), 'sources': e.get('sources')}, srcs)
                concluded[ev] = str(e.get('date') or '')
        for k, tag in (('occupation', 'OCCU'), ('religion', 'RELI'), ('education', 'EDUC')):
            if d.get(k):
                g.add(1, tag, plain(d[k]))
        if d.get('military'):
            g.add(1, 'EVEN', plain(d['military']))
            g.add(2, 'TYPE', 'Military service')
        for a in sorted(by_person.get(pid, []), key=lambda a: archive.date_key(a.get('date'))):
            t = a.get('type') or 'event'
            if t in concluded and str(a.get('date') or '') == concluded[t]:
                continue
            tag = TAG.get(t, 'EVEN')
            if tag in PAYLOAD and not (a.get('value') or a.get('as_recorded')):
                tag = 'EVEN'
            event(g, 1, tag, a, srcs, typ=None if tag != 'EVEN' else t.replace('_', ' ').capitalize())
        for f in d.get('family_as_child') or []:
            if f in fams:
                g.add(1, 'FAMC', f'@{f}@')
        for f in d.get('family_as_spouse') or []:
            if f in fams:
                g.add(1, 'FAMS', f'@{f}@')
        if d.get('living') is True:
            g.add(1, 'NOTE', 'Living person.')
    for fid, d in sorted(fams.items()):
        g.add(0, 'FAM', xref=fid)
        for k, tag in (('husband', 'HUSB'), ('wife', 'WIFE')):
            if d.get(k) in people:
                g.add(1, tag, f'@{d[k]}@')
        for c in archive.ids_in(d.get('children')):
            if c in people:
                g.add(1, 'CHIL', f'@{c}@')
        m = d.get('marriage')
        if isinstance(m, dict) and (m.get('date') or m.get('place')):
            event(g, 1, 'MARR', {'date': m.get('date'), 'place': m.get('place'), 'value': m.get('note'),
                                 'sources': m.get('sources') or d.get('sources')}, srcs)
        for s in archive.ids_in(d.get('sources')):
            if s in srcs:
                g.add(1, 'SOUR', f'@{s}@')
        for k in ('note', 'husband_note', 'wife_note'):
            if d.get(k):
                g.add(1, 'NOTE', plain(d[k]))
        if d.get('children_unlinked'):
            g.add(1, 'NOTE', 'Children named without a person record: ' + '; '.join(plain(x) for x in d['children_unlinked']))
    for sid, d in sorted(srcs.items()):
        g.add(0, 'SOUR', xref=sid)
        g.add(1, 'TITL', plain(d.get('title') or sid))
        if d.get('repository'):
            g.add(1, 'PUBL', plain(d['repository']))
        note = '\n'.join(x for x in (plain(d.get('citation')), str(d.get('url') or '')) if x)
        if note:
            g.add(1, 'NOTE', note)
    g.add(0, 'TRLR')
    return '\n'.join(g.lines) + '\n'


def sqlite(path, people, fams, srcs, asr):
    if os.path.exists(path):
        os.remove(path)
    db = sqlite3.connect(path)
    db.executescript('''
      create table people(id text primary key, given text, surname text, married_surname text, sex text,
        living text, birth_date text, birth_place text, death_date text, death_place text, data json);
      create table families(id text primary key, husband text, wife text, marriage_date text,
        marriage_place text, data json);
      create table children(family text, child text, position int);
      create table sources(id text primary key, title text, type text, citation text, url text, data json);
      create table assertions(id text primary key, source text, type text, date text, sort_date text,
        place text, value text, as_recorded text, confidence text, data json);
      create table assertion_persons(assertion text, person text);
      create table assertion_sources(assertion text, source text);
    ''')
    js = lambda d: json.dumps({k: v for k, v in d.items() if not k.startswith('_')}, ensure_ascii=False, default=str)
    for pid, d in people.items():
        b, de = d.get('birth') or {}, d.get('death') or {}
        db.execute('insert into people values (?,?,?,?,?,?,?,?,?,?,?)',
                   (pid, d.get('given'), d.get('surname'), d.get('married_surname'), d.get('sex'), str(d.get('living')),
                    b.get('date'), b.get('place'), de.get('date'), de.get('place'), js(d)))
    for fid, d in fams.items():
        m = d.get('marriage') or {}
        db.execute('insert into families values (?,?,?,?,?,?)',
                   (fid, d.get('husband'), d.get('wife'), m.get('date'), m.get('place'), js(d)))
        for n, c in enumerate(archive.ids_in(d.get('children'))):
            db.execute('insert into children values (?,?,?)', (fid, c, n))
    for sid, d in srcs.items():
        db.execute('insert into sources values (?,?,?,?,?,?)',
                   (sid, d.get('title'), d.get('type'), d.get('citation'), d.get('url'),
                    js({k: v for k, v in d.items() if k != 'facts'})))
    for a in asr:
        y, mo, da = archive.date_key(a.get('date'))
        db.execute('insert or replace into assertions values (?,?,?,?,?,?,?,?,?,?)',
                   (a.get('id'), a['_source'], a.get('type'), a.get('date'), f'{y:04d}-{mo:02d}-{da:02d}',
                    a.get('place'), a.get('value'), a.get('as_recorded'), a.get('confidence'), js(a)))
        for p in archive.persons_of(a):
            db.execute('insert into assertion_persons values (?,?)', (a.get('id'), p))
        for s in a['_sources']:
            db.execute('insert into assertion_sources values (?,?)', (a.get('id'), s))
    db.commit()
    db.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default='exports')
    ap.add_argument('--gedcom-only', action='store_true')
    args = ap.parse_args()
    people, fams, srcs, asr = archive.load_all()
    os.makedirs(args.out, exist_ok=True)
    ged = gedcom(people, fams, srcs, asr)
    with open(os.path.join(args.out, 'family.ged'), 'w', encoding='utf-8') as fh:
        fh.write(ged)
    print(f'wrote {args.out}/family.ged: {len(people)} people, {len(fams)} families, {len(srcs)} sources')
    if not args.gedcom_only:
        sqlite(os.path.join(args.out, 'genealogy.sqlite'), people, fams, srcs, asr)
        print(f'wrote {args.out}/genealogy.sqlite: {len(asr)} assertions')


if __name__ == '__main__':
    main()
