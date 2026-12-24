#!/usr/bin/env python3
"""Family articles: research packets, validation, and stale-article detection.

Articles live in articles/A####-slug.md (front matter + Markdown body). The style guide is
articles/STYLE.md; the format is described in articles/README.md.

    python3 tools/articles.py dossier --surname Alder --from P0001     # research packet for a line
    python3 tools/articles.py dossier --people P0100,P0101            # packet for chosen people
    python3 tools/articles.py check                                   # validate all articles + list stale ones
    python3 tools/articles.py stamp A0001                             # mark an article as up to date
    python3 tools/articles.py status                                  # rewrite articles/STATUS.md
    python3 tools/articles.py remap id-map.yaml           # after source ids change

An article is *stale* when a source that touches one of its `people:` was added or edited
after the article was last stamped. `stamp` records a short hash of every such source in the
article's `sources_seen:` map, so the check needs no git history and survives rebases.
"""
import argparse, glob, hashlib, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive  # noqa: E402

TYPES = {
    'line-history': 'Line history',
    'migration': 'Migration story',
    'life-in-records': 'A life in records',
    'in-history': 'Ancestors in history',
    'place': 'Place piece',
    'mystery': 'Mystery and brick wall',
    'did-you-know': 'Did you know?',
}
REQUIRED = ('id', 'title', 'type', 'summary', 'people', 'written')
SID = re.compile(r'\bS\d{4}\b')
PID = re.compile(r'\bP\d{4}\b')
FAMILY_WORDS = re.compile(r'family (story|stories|tradition|memory|memories|knowledge|recollection|lore)|'
                          r'remember|recall|according to (the )?family|was told|is told|tells|told the|'
                          r'family says|passed down|handed down', re.I)

FAMILY_SOURCE = re.compile(r'family[ -]knowledge|recollection|family (story|tradition|memory|lore)|oral history|'
                           r'told by|interview', re.I)


def is_family_source(d):
    """Family knowledge (what relatives remember), stricter than archive.is_family, which also
    catches published compiled genealogies."""
    return bool(FAMILY_SOURCE.search(' '.join(str(d.get(k) or '') for k in ('title', 'type', 'information'))))


# ----------------------------------------------------------------------------- loading
def load_articles(root='.'):
    out = {}
    for f in sorted(glob.glob(os.path.join(root, 'articles', 'A[0-9][0-9][0-9][0-9]-*.md'))):
        text = open(f, encoding='utf-8').read()
        fm, body = archive.split_front_matter(text)
        try:
            meta = archive._plain(archive.yaml.safe_load(fm) or {}) if fm else {}
        except Exception as e:  # noqa: BLE001
            meta = {'_error': str(e).splitlines()[0]}
        meta['_file'] = os.path.normpath(f)
        meta['_body'] = body
        aid = str(meta.get('id') or os.path.basename(f)[:5])
        out[aid] = meta
    return out


def source_hashes(root='.'):
    """{S####: short hash of its YAML + narrative file}."""
    notes = archive._narratives(os.path.join(root, 'sources', 'S*.md'))
    out = {}
    for sid, (_, f) in archive.raw_records('sources', root).items():
        h = hashlib.sha1(open(f, 'rb').read())
        if sid in notes:
            h.update(open(notes[sid], 'rb').read())
        out[sid] = h.hexdigest()[:10]
    return out


def sources_touching(people_ids, assertions):
    """Source ids with an assertion about any of these people (plus their supporting sources)."""
    want = set(people_ids)
    out = set()
    for a in assertions:
        if want & set(archive.persons_of(a)):
            out.update(a['_sources'])
    return out


def article_scope(meta, assertions, people_data=None):
    """Sources an article depends on: every source about its people, plus every source it cites."""
    scope = sources_touching(archive.ids_in(meta.get('people')), assertions)
    scope |= set(SID.findall(meta.get('_body', '')))
    if people_data:
        # a person's own birth/death/burial conclusions can cite sources too
        for p in archive.ids_in(meta.get('people')):
            d = people_data.get(p) or {}
            for k in ('birth', 'death', 'burial'):
                if isinstance(d.get(k), dict):
                    scope |= set(archive.ids_in(d[k].get('sources')))
    return scope


def staleness(meta, hashes, assertions, people_data=None):
    """(new sources, changed sources) since the article was stamped."""
    seen = meta.get('sources_seen') or {}
    if not isinstance(seen, dict):
        seen = {}
    new, changed = [], []
    for sid in sorted(article_scope(meta, assertions, people_data)):
        if sid not in hashes:
            continue
        if sid not in seen:
            new.append(sid)
        elif str(seen[sid]) != hashes[sid]:
            changed.append(sid)
    return new, changed


# ----------------------------------------------------------------------------- check
def paragraphs(body):
    """Prose paragraphs of an article body (skips headings, tables, images, notes, lists' markers)."""
    out, cur = [], []
    for line in body.split('\n'):
        s = line.strip()
        if not s or s.startswith('#') or s.startswith('|') or s.startswith('!['):
            if cur:
                out.append(' '.join(cur))
                cur = []
            continue
        if s.startswith('<!--'):
            continue
        cur.append(s)
    if cur:
        out.append(' '.join(cur))
    return out


def check(root='.', quiet=False):
    """Returns (errors, review, stale) as {heading: [lines]}."""
    errors, review, stale = defaultdict(list), defaultdict(list), {}
    arts = load_articles(root)
    people = {k: d for k, (d, _) in archive.raw_records('people', root).items()}
    srcs = {k: d for k, (d, _) in archive.raw_records('sources', root).items()}
    asr = archive.all_assertions(root)
    hashes = source_hashes(root)
    family_srcs = {k for k, d in srcs.items() if is_family_source(d)}
    for aid, m in arts.items():
        f = m['_file']
        if m.get('_error'):
            errors['article front matter does not parse'].append(f'{f}: {m["_error"]}')
            continue
        if not os.path.basename(f).startswith(aid + '-'):
            errors['article id does not match file name'].append(f'{f}: id {aid}')
        for k in REQUIRED:
            if not m.get(k):
                errors['article missing a required field'].append(f'{aid}: {k}')
        if m.get('type') and m['type'] not in TYPES:
            errors['article type not recognised'].append(f'{aid}: {m["type"]} (use one of {", ".join(TYPES)})')
        body = m['_body']
        for x in sorted(set(PID.findall(body)) | set(archive.ids_in(m.get('people')))):
            if x not in people:
                errors['article names a person id that does not exist'].append(f'{aid}: {x}')
        for x in sorted(set(SID.findall(body))):
            if x not in srcs:
                errors['article cites a source that does not exist'].append(f'{aid}: {x}')
        for x in sorted(set(re.findall(r'\bA\d{4}\b', body))):
            if x not in arts:
                errors['article links to an article that does not exist'].append(f'{aid}: {x}')
        for para in paragraphs(body):
            text = re.sub(r'^[-*>]\s*|^\d+\.\s*', '', para)
            if len(text) < 60 or text.startswith('_') and text.endswith('_'):
                continue   # short captions, italic editor's notes
            if text.endswith(':') and len(text) < 200:
                continue   # a sentence introducing a list
            if re.search(r'\]\(A\d{4}\)', text) and len(text) < 220 and not SID.search(text):
                continue   # a short "see also" pointer to another story
            cited = set(SID.findall(text))
            if not cited:
                review['ARTICLE: paragraph with no source cited'].append(f'{aid}: "{text[:70]}..."')
            elif cited <= family_srcs and not FAMILY_WORDS.search(text):
                review['ARTICLE: family-knowledge claim not labelled as a family story'].append(
                    f'{aid}: "{text[:70]}..."')
        new, changed = staleness(m, hashes, asr, people)
        if new or changed:
            stale[aid] = (new, changed)
    return errors, review, stale


# ----------------------------------------------------------------------------- stamp
def stamp(aid, root='.'):
    arts = load_articles(root)
    if aid not in arts:
        sys.exit(f'no article {aid}')
    m = arts[aid]
    people = {k: d for k, (d, _) in archive.raw_records('people', root).items()}
    asr = archive.all_assertions(root)
    hashes = source_hashes(root)
    scope = sorted(s for s in article_scope(m, asr, people) if s in hashes)
    text = open(m['_file'], encoding='utf-8').read()
    fm, body = archive.split_front_matter(text)
    fm = re.sub(r'^sources_seen:.*?(?=^\S|\Z)', '', fm + '\n', flags=re.M | re.S).rstrip('\n')
    fm = re.sub(r'^reviewed:.*\n?', '', fm + '\n', flags=re.M).rstrip('\n')
    import datetime
    fm += f'\nreviewed: {datetime.date.today().isoformat()}\nsources_seen:\n' + \
          ''.join(f'  {s}: {hashes[s]}\n' for s in scope)
    open(m['_file'], 'w', encoding='utf-8').write('---\n' + fm.rstrip('\n') + '\n---\n' + body)
    print(f'{aid}: stamped against {len(scope)} sources')


# ----------------------------------------------------------------------------- status
def write_status(root='.'):
    arts = load_articles(root)
    errors, review, stale = check(root, quiet=True)
    lines = ['# Articles status', '',
             'Generated by `python3 tools/articles.py status`. Do not edit by hand.', '',
             '| Article | Type | Line | Reviewed | State |', '| --- | --- | --- | --- | --- |']
    for aid, m in arts.items():
        st = 'up to date'
        if aid in stale:
            new, changed = stale[aid]
            st = 'NEEDS UPDATE: ' + ', '.join(
                ([f'{len(new)} new source(s) ({", ".join(new[:6])}{"..." if len(new) > 6 else ""})'] if new else []) +
                ([f'{len(changed)} edited ({", ".join(changed[:6])}{"..." if len(changed) > 6 else ""})'] if changed else []))
        rel = os.path.relpath(m['_file'], root)
        lines.append(f'| [{aid} {m.get("title", "")}]({os.path.relpath(rel, "articles")}) | '
                     f'{TYPES.get(m.get("type"), m.get("type"))} | {m.get("line", "")} | {m.get("reviewed", "never")} | {st} |')
    open(os.path.join(root, 'articles', 'STATUS.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print(f'wrote articles/STATUS.md: {len(arts)} articles, {len(stale)} need updating')


# ----------------------------------------------------------------------------- remap
def remap(mapfile, root='.'):
    """Rewrite article citations after source ids change. mapfile: {old: new or [new, ...]}.
    A citation of an old id that split into several becomes all the new ids, in order."""
    mp = archive.read_yaml(mapfile)
    mp = {str(k): ([str(x) for x in v] if isinstance(v, list) else [str(v)]) for k, v in mp.items()}
    n = 0
    for aid, m in load_articles(root).items():
        text = open(m['_file'], encoding='utf-8').read()
        fm, body = archive.split_front_matter(text)

        def rep(x):
            new = mp.get(x.group(0))
            return ', '.join(new) if new else x.group(0)
        new_body = SID.sub(rep, body)
        # sources_seen keys are dropped for remapped ids, so the article shows as needing review
        new_fm = re.sub(r'^  (S\d{4}): \S+\n', lambda x: '' if x.group(1) in mp else x.group(0), fm + '\n', flags=re.M)
        if new_body != body or new_fm.rstrip('\n') != fm.rstrip('\n'):
            open(m['_file'], 'w', encoding='utf-8').write('---\n' + new_fm.rstrip('\n') + '\n---\n' + new_body)
            n += 1
    print(f'remapped citations in {n} articles')


# ----------------------------------------------------------------------------- dossier
def dossier(args, root='.'):
    people, fams, srcs, asr = archive.load_all(root)
    parents = defaultdict(list)
    spouses = defaultdict(set)
    children = defaultdict(list)
    for f in fams.values():
        hw = [x for x in (archive.ids_in(f.get('husband')) + archive.ids_in(f.get('wife')))]
        for c in archive.ids_in(f.get('children')):
            parents[c] += hw
            for x in hw:
                children[x].append(c)
        for x in hw:
            spouses[x] |= set(hw) - {x}
    chosen = []
    if args.people:
        chosen = [x.strip() for x in args.people.split(',') if x.strip()]
    else:
        stem = args.surname.lower()
        gen = {args.start: 0}
        queue = [args.start]
        while queue:
            x = queue.pop(0)
            for p in parents[x]:
                if p not in gen:
                    gen[p] = gen[x] + 1
                    queue.append(p)
        line = [p for p in gen if stem in str(people.get(p, {}).get('surname', '')).lower()
                or stem in ' '.join(map(str, people.get(p, {}).get('alt_surnames') or [])).lower()]
        line.sort(key=lambda p: -gen[p])
        for p in line:
            chosen.append(p)
            for s in sorted(spouses[p]):
                if s not in chosen and s in gen:
                    chosen.append(s)
        chosen.append(args.start) if args.start not in chosen else None
    by_person = defaultdict(list)
    for a in asr:
        for p in archive.persons_of(a):
            by_person[p].append(a)

    def nm(p):
        d = people.get(p) or {}
        return f'{d.get("given", "")} {d.get("surname", "")}'.strip() + f' ({p})'
    out = []
    for p in chosen:
        d = people.get(p)
        if not d:
            continue
        out.append('=' * 90)
        out.append(f'{nm(p)}  sex {d.get("sex")}  living {d.get("living")}')
        for k in ('alt_surnames', 'also_known_as', 'occupation', 'religion', 'church', 'education', 'military'):
            if d.get(k):
                out.append(f'  {k}: {d[k]}')
        for k in ('birth', 'death', 'burial'):
            if isinstance(d.get(k), dict):
                out.append(f'  {k}: ' + '; '.join(f'{a}={b}' for a, b in d[k].items()))
        out.append('  parents: ' + ', '.join(nm(x) for x in parents[p]))
        out.append('  spouses: ' + ', '.join(nm(x) for x in sorted(spouses[p])))
        out.append('  children: ' + ', '.join(nm(x) for x in children[p]))
        rows = sorted(by_person[p], key=lambda a: archive.date_key(a.get('date')))
        for a in rows:
            src = ','.join(a['_sources']) or 'unsourced'
            fam = ' FAMILY-KNOWLEDGE' if a['_sources'] and all(is_family_source(srcs.get(s) or {}) for s in a['_sources']) else ''
            out.append(f'  - {a.get("date", "")} [{a.get("type")}] {a.get("value", "")} @ {a.get("place", "")} '
                       f'<{a.get("confidence")}{fam}> {src}')
            if a.get('as_recorded') and args.verbose:
                out.append(f'      as recorded: {a["as_recorded"]}')
            if a.get('note') and args.verbose:
                out.append(f'      note: {a["note"]}')
        body = re.sub(r'## Timeline.*?(?=^## |\Z)', '', d.get('_body', ''), flags=re.S | re.M).strip()
        if body and args.narrative:
            out.append('  --- narrative ---')
            out.extend('  ' + l for l in body.split('\n') if l.strip())
    print('\n'.join(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    d = sub.add_parser('dossier', help='print a research packet for a line or a set of people')
    d.add_argument('--surname')
    d.add_argument('--from', dest='start', default='P0001')
    d.add_argument('--people')
    d.add_argument('--verbose', action='store_true', help='include as-recorded text and notes')
    d.add_argument('--narrative', action='store_true', help="include each person's narrative")
    sub.add_parser('check', help='validate articles and list stale ones')
    s = sub.add_parser('stamp', help='mark an article as reviewed against the current sources')
    s.add_argument('ids', nargs='+')
    sub.add_parser('status', help='rewrite articles/STATUS.md')
    r = sub.add_parser('remap', help='rewrite article citations from an old-to-new source id map')
    r.add_argument('mapfile')
    a = ap.parse_args()
    if a.cmd == 'dossier':
        if not a.people and not a.surname:
            ap.error('give --surname or --people')
        dossier(a)
    elif a.cmd == 'stamp':
        for i in a.ids:
            stamp(i)
    elif a.cmd == 'remap':
        remap(a.mapfile)
    elif a.cmd == 'status':
        write_status()
    else:
        errors, review, stale = check()
        for title, coll in (('ERRORS', errors), ('Review', review)):
            n = sum(len(v) for v in coll.values())
            print(f'=== {title}: {n} ===')
            for k, v in sorted(coll.items()):
                print(f'{k} ({len(v)}):')
                for x in v:
                    print('  ', x)
        print(f'=== Stale articles: {len(stale)} ===')
        for aid, (new, changed) in stale.items():
            print(f'  {aid}: new {", ".join(new) or "-"}; edited {", ".join(changed) or "-"}')
        sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
