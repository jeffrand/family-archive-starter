#!/usr/bin/env python3
"""Consistency check over the archive (data/ records + narrative files).

Errors break the archive (bad YAML, ids that point nowhere, missing required fields) and
make the script exit 1. Review items are gaps worth fixing but not wrong. Run after every
batch of work; errors must be 0 before you commit.
"""
import datetime, glob, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive  # noqa: E402

errors, review = defaultdict(list), defaultdict(list)
cfg = archive.config()


def load(kind):
    out = {}
    for f in sorted(glob.glob(f'data/{kind}/*.yaml')):
        try:
            d = archive.read_yaml(f)
        except Exception as e:  # noqa: BLE001
            errors['YAML that does not parse'].append(f'{f}: {str(e).splitlines()[0]}')
            continue
        base = os.path.basename(f)[:-5]
        if str(d.get('id')) != base:
            errors['id does not match file name'].append(f'{f}: id {d.get("id")}')
        out[base] = d
    return out


people, fams, srcs = load('people'), load('families'), load('sources')
quests = {os.path.basename(f)[:5] for f in glob.glob('questions/Q*.md')}
proofs = {os.path.basename(f)[:6] for f in glob.glob('proofs/PR*.md')}
known = set(people) | set(fams) | set(srcs) | quests | proofs


def need(ids, coll, where, what):
    for x in ids:
        if x not in coll:
            errors[f'{what} that does not exist'].append(f'{x} (in {where})')


ISO_TS_RE = re.compile(r'^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}Z)?$')


def check_timestamps(d, f):
    c, u = d.get('created'), d.get('updated')
    for k, v in (('created', c), ('updated', u)):
        if v is not None and not ISO_TS_RE.match(str(v)):
            errors['invalid created/updated timestamp (use YYYY-MM-DDTHH:MM:SSZ)'].append(f'{f}: {k}={v}')
    if c and u and ISO_TS_RE.match(str(c)) and ISO_TS_RE.match(str(u)) and str(u) < str(c):
        errors['updated timestamp is earlier than created'].append(f'{f}: created={c}, updated={u}')


if cfg['start_person'] not in people:
    errors['start_person in archive.yaml is not in the archive'].append(str(cfg['start_person']))

# ---------------------------------------------------------------- people
for pid, d in people.items():
    f = f'data/people/{pid}.yaml'
    check_timestamps(d, f)
    for k in ('given', 'surname', 'sex', 'living'):
        if k not in d:
            errors['person missing a required field'].append(f'{f}: {k}')
    if str(d.get('sex', 'U'))[:1].upper() not in 'MFU':
        errors['sex must be M, F or U'].append(f'{f}: {d.get("sex")}')
    for ev in ('birth', 'death', 'burial'):
        e = d.get(ev)
        if e is not None and not isinstance(e, dict):
            errors[f'{ev} must be a mapping'].append(f)
        elif e:
            need(archive.ids_in(e.get('sources')), srcs, f, 'source')
    for k in ('family_as_child', 'family_as_spouse'):
        if k in d:
            errors['family links belong in data/families, not the person'].append(f'{f}: {k}')

# ---------------------------------------------------------------- families
child_of = defaultdict(list)
for fid, d in fams.items():
    f = f'data/families/{fid}.yaml'
    need([x for x in (d.get('husband'), d.get('wife')) if x], people, f, 'person')
    need(archive.ids_in(d.get('children')), people, f, 'person')
    need(archive.ids_in(d.get('sources')), srcs, f, 'source')
    for c in archive.ids_in(d.get('children')):
        child_of[c].append(fid)
    if not d.get('sources'):
        review['family citing no source'].append(f)
    if not d.get('children') and not d.get('children_unlinked'):
        review['family with no children listed'].append(f)
for c, fs in child_of.items():
    if len(fs) > 1:
        review['person listed as a child in more than one family (adoption? duplicate?)'].append(f'{c}: {", ".join(fs)}')

# ---------------------------------------------------------------- sources and assertions
seen_ids = {}
has_asr = defaultdict(int)
for sid, d in srcs.items():
    f = f'data/sources/{sid}.yaml'
    check_timestamps(d, f)
    if not d.get('title'):
        errors['source with no title'].append(f)
    if not (d.get('citation') or archive.is_family(d)):
        review['source with no citation'].append(f)
    if archive.names_several_records(d):
        errors['source bundles several records: write one source per record'].append(f'{f}: {str(d.get("title"))[:70]}')
    ls = d.get('link_status')
    if ls and ls not in ('confirmed', 'open'):
        errors['link_status must be confirmed or open'].append(f'{f}: {ls}')
    if ls == 'open':
        if not d.get('open_reason'):
            errors['open claim with no open_reason'].append(f)
        review['claim with no record found yet (open_reason says what would settle it)'].append(f'{sid}: {str(d.get("title"))[:70]}')
RESEARCH_VALUE = re.compile(r'saved to media/|staged at media/|\bQ\d{4}\b|\b(debunk|refut)|disprov(ed|en|ing)|correcting |pedigree collapse', re.I)
for a in archive.all_assertions():
    where = a['_file']
    aid = a.get('id')
    if not aid:
        errors['assertion with no id'].append(f'{where}: {archive.assertion_text(a)[:50]}')
    elif aid in seen_ids:
        errors['assertion id used twice'].append(f'{aid} ({where}, {seen_ids[aid]})')
    else:
        seen_ids[aid] = where
    ps = archive.persons_of(a)
    need(ps, people, f'{where} {aid}', 'person')
    for p in ps:
        has_asr[p] += 1
    if not ps and not a.get('unidentified'):
        errors['assertion about nobody (give persons: or unidentified:)'].append(f'{where} {aid}')
    if a.get('unidentified'):
        review['assertion about a person not yet identified'].append(f'{aid}: {a.get("unidentified")}')
    need(a['_sources'], srcs, f'{where} {aid}', 'source')
    if a.get('type') not in archive.EVENT_TYPES:
        errors['assertion type not in the list (see data/SCHEMA.md)'].append(f'{aid}: {a.get("type")}')
    if a.get('timeline', True) is not False and ps and RESEARCH_VALUE.search(archive.assertion_text(a)):
        errors['timeline entry talks about the research (reword it, or set timeline: false)'].append(
            f'{aid}: {archive.assertion_text(a)[:60]}')
    c = str(a.get('confidence') or '')
    if c and c not in archive.CONFIDENCE:
        review['confidence written as free text (use one of the five values, explain in note:)'].append(f'{aid}: {c[:60]}')
    if not a['_sources']:
        review['assertion with no source'].append(f'{aid}: {archive.assertion_text(a)[:60]}')
    if a.get('date') and not re.search(r'\d{4}', str(a['date'])):
        review['assertion date with no year'].append(f'{aid}: {a["date"]}')

# ---------------------------------------------------------------- narrative files
for path in sorted(glob.glob('people/P*.md') + glob.glob('sources/S*.md') + glob.glob('families/F*.md')):
    m = archive.ID_RE.match(os.path.basename(path))
    rid = m.group(1) if m else None
    coll = {'P': people, 'S': srcs, 'F': fams}[rid[0]] if rid else {}
    if rid not in coll:
        errors['narrative file with no data record'].append(path)
    text = open(path, encoding='utf-8').read()
    if text.startswith('---'):
        errors['narrative file has front matter (move it to data/)'].append(path)
    if rid and rid.startswith('P'):
        tl = re.search(r'^##\s+Timeline\s*$(.*?)(?=^##\s|\Z)', text, re.M | re.S)
        if tl and re.search(r'^\s*\|', tl.group(1), re.M):
            errors['timeline table typed into a narrative file (add assertions instead)'].append(path)
    for x in set(re.findall(r'\b(PR\d{4}|[PFSQ]\d{4})\b', text)):
        if x not in known:
            errors['narrative names an id that does not exist'].append(f'{x} (in {path})')
# A person's page and a family story tell the person's history, not the history of the research
# (METHODOLOGY.md, "The person's story, not the research").
RESEARCH_TALK = re.compile(
    r"\bsweep #?\d|\bbatch \d+[A-Z]?\b|added from (WikiTree|Ancestry|FamilySearch)|\(To research|\bQ\d{4}\b"
    r"|earlier versions? of this|(this|the) (page|article|story|archive|file) (used to|once|had|previously|wrongly)"
    r"|(found|added|corrected|removed|merged|checked)\W+(on )?\d{1,2} [A-Z][a-z]{2,8} 20[2-9]\d"
    r"|(?:^|[.] |\*\*|## )(still to find|next steps?|what would settle it|what could still be found)|^## Open questions"
    r"|not yet (been )?(found|searched|located|read)|(has|have) not been (found|searched|located|read)"
    r"|\b(debunk|disprov|refut)(s|ed|es|en|ing)?\b|saved to media/", re.I | re.M)
for path in sorted(glob.glob('people/P*.md') + glob.glob('articles/A*.md')):
    text = open(path, encoding='utf-8').read()
    if path.startswith('articles/'):
        text = re.sub(r'\A---\n(.*?)\n---\n', lambda m: '\n'.join(re.findall(r'(?m)^(?:title|summary):.*', m.group(1))) + '\n',
                      text, flags=re.S)
    for m in RESEARCH_TALK.finditer(text):
        errors['page talks about the research (METHODOLOGY.md, "The person\'s story, not the research")'].append(
            f'{path}: "{" ".join(m.group(0).split())}"')
narr = {archive.ID_RE.match(os.path.basename(p)).group(1) for p in glob.glob('people/P*.md')}
for pid in people:
    if pid not in narr:
        review['person with no narrative file'].append(pid)
    if not has_asr[pid]:
        review['person with no assertions (empty timeline)'].append(pid)


# ---------------------------------------------------------------- plausibility
plaus = defaultdict(list)
RANK = {'proven': 3, 'probable': 2, 'candidate': 1, 'family-knowledge': 1, 'conflict': 0}
by_p = defaultdict(list)
for a in archive.all_assertions():
    for p in archive.persons_of(a):
        by_p[p].append(a)


def year(s):
    m = re.search(r'\b(1[0-9]\d\d|20\d\d)\b', str(s or ''))
    return int(m.group(1)) if m else None


def best(pid, ev, words):
    c = people.get(pid, {}).get(ev)
    if isinstance(c, dict) and year(c.get('date')):
        return year(c.get('date'))
    cands = [a for a in by_p[pid] if a.get('type') in words and year(a.get('date'))
             and not re.match(r'(son|daughter|child|wife|husband)', str(a.get('value') or ''), re.I)]
    if not cands:
        return None
    a = max(cands, key=lambda a: (RANK.get(str(a.get('confidence')), 0), len(str(a.get('date')))))
    return year(a.get('date'))


B = {p: best(p, 'birth', ('birth', 'baptism')) for p in people}
# births known only as a span of years ('c. 1925-1945') are too loose for parent-age checks
RANGED = {p for p in people if not isinstance(people[p].get('birth'), dict) and
          all(re.search(r'\d{4}\s*[-\u2013]\s*\d{4}', str(a.get('date'))) for a in by_p[p]
              if a.get('type') in ('birth', 'baptism')) and any(a.get('type') in ('birth', 'baptism') for a in by_p[p])}
D = {p: best(p, 'death', ('death', 'burial')) for p in people}
this_year = datetime.date.today().year
PERSONAL = ('census', 'residence', 'occupation', 'education', 'military', 'marriage', 'naturalization',
            'immigration', 'emigration', 'travel', 'religion', 'divorce')
for p, d in people.items():
    b, de = B[p], D[p]
    if b and de and de < b:
        plaus['died before born'].append(f'{p}: born {b}, died {de}')
    if b and de and de - b > 108:
        plaus['lived past 108'].append(f'{p}: {b}-{de}')
    if d.get('living') is True and de:
        plaus['marked living but has a death or burial'].append(f'{p}: {de}')
    if d.get('living') is False and not de and b and b > this_year - 100:
        plaus['marked not living, born within 100 years, no death recorded'].append(f'{p}: b. {b}')
    if d.get('living') is not True and not de and b and b < this_year - 110 and d.get('living') is not False:
        plaus['living status unknown but born over 110 years ago'].append(f'{p}: b. {b}')
    yrs = defaultdict(set)
    for a in by_p[p]:
        y = year(a.get('date'))
        t = a.get('type')
        if t in ('birth', 'death') and y and str(a.get('confidence')) in ('proven', 'probable') \
                and not re.search(r'before|after|\bby\b|-\s*\d{4}|candidate', str(a.get('date'))) and not re.match(r'(son|daughter|child|wife|husband|brother|sister)', str(a.get('value') or ''), re.I):
            yrs[t].add(y)
        if y and t in PERSONAL and str(a.get('date')).strip()[:1].isdigit():
            if b and y < b:
                plaus['personal event before birth'].append(f'{a.get("id")} ({p} b. {b}): {y} {archive.assertion_text(a)[:50]}')
            if de and y > de + 1 and t not in ('naturalization',):
                plaus['personal event after death'].append(f'{a.get("id")} ({p} d. {de}): {y} {archive.assertion_text(a)[:50]}')
        if y and y > this_year:
            plaus['date in the future'].append(f'{a.get("id")}: {a.get("date")}')
    for t, ys in yrs.items():
        if ys and max(ys) - min(ys) > 2 and not isinstance(d.get(t), dict):
            plaus[f'{t} years disagree by more than 2 and no conclusion is recorded'].append(f'{p}: {sorted(ys)}')
    seen = set()
    for a in by_p[p]:
        k = (a.get('type'), str(a.get('date')), str(a.get('value')), str(a.get('as_recorded')), a.get('_source'))
        if k in seen:
            plaus['same assertion twice'].append(f'{p}: {a.get("id")} {str(a.get("value"))[:40]}')
        seen.add(k)
for fid, f in fams.items():
    h, w = f.get('husband'), f.get('wife')
    if h in people and str(people[h].get('sex'))[:1] == 'F':
        plaus['husband recorded as female'].append(f'{fid}: {h}')
    if w in people and str(people[w].get('sex'))[:1] == 'M':
        plaus['wife recorded as male'].append(f'{fid}: {w}')
    m = year((f.get('marriage') or {}).get('date')) if isinstance(f.get('marriage'), dict) else None
    for x in (h, w):
        if m and x in B and B[x] and m - B[x] < 14:
            plaus['married before 14'].append(f'{fid}: {x} b. {B[x]}, m. {m}')
        if m and x in D and D[x] and m > D[x]:
            plaus['married after death'].append(f'{fid}: {x} d. {D[x]}, m. {m}')
    if h in B and w in B and B[h] and B[w] and abs(B[h] - B[w]) > 30:
        plaus['spouses born more than 30 years apart'].append(f'{fid}: {B[h]} / {B[w]}')
    for c in archive.ids_in(f.get('children')):
        cb = B.get(c)
        if not cb or c in RANGED:
            continue
        if w in B and B[w] and not (13 <= cb - B[w] <= 55):
            plaus["mother's age at child's birth outside 13-55"].append(f'{fid}: {w} b. {B[w]}, {c} b. {cb}')
        if h in B and B[h] and not (14 <= cb - B[h] <= 80):
            plaus["father's age at child's birth outside 14-80"].append(f'{fid}: {h} b. {B[h]}, {c} b. {cb}')
        if w in D and D[w] and cb > D[w]:
            plaus['child born after mother died'].append(f'{fid}: {w} d. {D[w]}, {c} b. {cb}')
        if h in D and D[h] and cb > D[h] + 1:
            plaus['child born over a year after father died'].append(f'{fid}: {h} d. {D[h]}, {c} b. {cb}')
# ancestry loops
parents = defaultdict(set)
for f in fams.values():
    for c in archive.ids_in(f.get('children')):
        parents[c] |= {x for x in (f.get('husband'), f.get('wife')) if x}
for p in people:
    stack, seen = list(parents[p]), set()
    while stack:
        x = stack.pop()
        if x == p:
            plaus['person is their own ancestor'].append(p)
            break
        if x not in seen:
            seen.add(x)
            stack += list(parents[x])
for k, v in plaus.items():
    review['PLAUSIBILITY: ' + k] = v

# things that must never be stored here (docs/PRIVACY.md)
SSN = re.compile(r'\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b')
for path in sorted(glob.glob('data/*/*.yaml') + glob.glob('*/*.md') + glob.glob('*.md') + glob.glob('log/*.csv')):
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        if SSN.search(line):
            errors['looks like a Social Security number: remove it'].append(f'{path}:{n}')

# family stories (articles/): citations must resolve; stale stories are review items
try:
    import articles as _articles
    _ae, _ar, _stale = _articles.check('.')
    for k, v in _ae.items():
        errors[k] += v
    for k, v in _ar.items():
        review[k] += v
    for aid, (new, changed) in _stale.items():
        review['ARTICLE: story needs updating (new or edited sources about its people)'].append(
            f'{aid}: {len(new)} new, {len(changed)} edited - see articles/STATUS.md')
except Exception as e:  # noqa: BLE001
    errors['articles check failed'].append(str(e))

# reserved IDs (data/reserved_ids.yaml): prevent reuse of pruned IDs/media so prune PRs remain cleanly revertible
if os.path.exists('data/reserved_ids.yaml'):
    try:
        import yaml as _yaml
        res = _yaml.safe_load(open('data/reserved_ids.yaml', encoding='utf-8')) or {}
        for pid in set(res.get('people') or []) & set(people):
            errors['reused reserved person id (see data/reserved_ids.yaml)'].append(pid)
        for fid in set(res.get('families') or []) & set(fams):
            errors['reused reserved family id (see data/reserved_ids.yaml)'].append(fid)
        for sid in set(res.get('sources') or []) & set(srcs):
            errors['reused reserved source id (see data/reserved_ids.yaml)'].append(sid)
        for mf in (res.get('media') or []):
            if os.path.exists(mf):
                errors['reused reserved media path (see data/reserved_ids.yaml)'].append(mf)
    except Exception as e:  # noqa: BLE001
        errors['reserved_ids.yaml check failed'].append(str(e))


def show(title, coll):
    n = sum(len(v) for v in coll.values())
    print(f'\n=== {title}: {n} ===')
    for k in sorted(coll):
        v = coll[k]
        print(f'\n{k} ({len(v)}):')
        for x in sorted(v)[:25]:
            print('  ', x)
        if len(v) > 25:
            print(f'   ... and {len(v) - 25} more')
    return n


ne = show('ERRORS (must be 0)', errors)
nr = show('Review', review)
print(f'\n{len(people)} people, {len(fams)} families, {len(srcs)} sources, {len(seen_ids)} assertions; '
      f'{ne} errors, {nr} review items')
sys.exit(1 if ne else 0)
