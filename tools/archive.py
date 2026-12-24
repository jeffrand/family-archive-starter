#!/usr/bin/env python3
"""Shared loader for the structured archive (data/) and its narrative files.

Layout (see data/SCHEMA.md):
    data/people/P####.yaml     identity and concluded vital events of one person
    data/families/F####.yaml   partners, children, marriage
    data/sources/S####.yaml    one record: citation, links, media, and its `assertions:`
    people/P####-slug.md       narrative only (lead, biography, what is uncertain)
    families/F####.md          optional notes about a family
    sources/S####-slug.md      optional transcription and assessment of a record

Every other tool reads the archive through this module, so the file format lives in one
place. load_people/load_families/load_sources return dicts shaped like the old front
matter (plus `_body`, `_raw`, `_file`, `_time`), so older code keeps working, with each
person's timeline table generated from the assertions that name them.
"""
import datetime, glob, os, re, subprocess, sys, unicodedata

try:
    import yaml
except ImportError:
    sys.exit('PyYAML is missing. Install it with:  python3 -m pip install -r requirements.txt')

ID_RE = re.compile(r'^(PR\d{4}|[PFSQ]\d{4})')
CONFIDENCE = ('family-knowledge', 'candidate', 'probable', 'proven', 'conflict')
EVENT_TYPES = ('birth', 'baptism', 'death', 'burial', 'marriage', 'divorce', 'census', 'residence',
               'immigration', 'emigration', 'naturalization', 'military', 'education', 'occupation',
               'religion', 'property', 'court', 'obituary', 'family', 'travel', 'event')


# ----------------------------------------------------------------------------- yaml
class _Dumper(yaml.SafeDumper):
    pass


def _str(dumper, s):
    style = '|' if '\n' in s else None
    return dumper.represent_scalar('tag:yaml.org,2002:str', s, style=style)


_Dumper.add_representer(str, _str)


def dump(d):
    return yaml.dump(d, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=100,
                     default_flow_style=None)


def _plain(v):
    """Dates and other YAML scalars back to plain strings, recursively."""
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_plain(x) for x in v]
    return v


def read_yaml(path):
    with open(path, encoding='utf-8') as fh:
        return _plain(yaml.safe_load(fh) or {})


def split_front_matter(text):
    m = re.match(r'---\s*\n(.*?)\n---\s*\n?(.*)', text, re.S)
    if not m:
        return '', text
    return m.group(1), m.group(2)


DEFAULTS = {'site_name': 'Family Archive', 'tagline': '', 'start_person': 'P0001', 'repo_url': '',
            'website_living_people': 'hide', 'example_data': False}
LIVING_MODES = ('hide', 'limited', 'full')


def config(root='.'):
    """Settings from archive.yaml, with defaults for anything left out."""
    path = os.path.join(root, 'archive.yaml')
    if not os.path.exists(path):
        sys.exit('archive.yaml not found. Run the tools from the top folder of the repository.')
    given = read_yaml(path)
    unknown = set(given) - set(DEFAULTS)
    if unknown:
        sys.exit(f'archive.yaml: unknown setting {", ".join(sorted(unknown))}')
    cfg = {**DEFAULTS, **{k: v for k, v in given.items() if v is not None}}
    if cfg['website_living_people'] not in LIVING_MODES:
        sys.exit(f'archive.yaml: website_living_people must be one of {", ".join(LIVING_MODES)}')
    return cfg


_times = {}


def git_time(path):
    """When a file last changed, from one pass over the git log (asking git file by file takes
    minutes in a large archive). Files git does not know yet use their own modification time."""
    if not _times:
        _times[''] = 0
        try:
            log = subprocess.run(['git', '-c', 'core.quotepath=off', 'log', '--format=%x00%ct', '--name-only', '--relative'],
                                 capture_output=True, text=True, timeout=120).stdout
        except (OSError, subprocess.TimeoutExpired):
            log = ''
        when = 0
        for line in log.split('\n'):
            if line.startswith('\0'):
                when = int(line[1:])
            elif line:
                _times.setdefault(line, when)
    return _times.get(os.path.normpath(path)) or int(os.path.getmtime(path))


def ids_in(v):
    """Source/person ids in a value: 'S0024-slug' -> 'S0024'; lists and comma strings too."""
    if v is None:
        return []
    if not isinstance(v, list):
        v = re.split(r'[,;\s]+', str(v))
    out = []
    for x in v:
        m = ID_RE.match(str(x).strip())
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def date_key(s):
    s = str(s or '')
    m = re.search(r'(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?', s)
    if not m:
        return (9999, 99, 99)
    y, mo, d = int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0)
    if re.search(r'before', s, re.I):
        return (y - 1, 99, 99)
    return (y, mo, d)


# ----------------------------------------------------------------------------- raw loading
def _narratives(pattern):
    """{id: path} for narrative markdown files."""
    out = {}
    for f in sorted(glob.glob(pattern)):
        m = ID_RE.match(os.path.basename(f))
        if m:
            out[m.group(1)] = os.path.normpath(f)
    return out


def _body(path):
    if not path:
        return ''
    text = open(path, encoding='utf-8').read()
    return split_front_matter(text)[1]


def raw_records(kind, root='.'):
    """{id: (yaml_dict, yaml_path)} for data/<kind>/*.yaml."""
    out = {}
    for f in sorted(glob.glob(os.path.join(root, 'data', kind, '*.yaml'))):
        d = read_yaml(f)
        rid = str(d.get('id') or os.path.basename(f)[:-5])
        out[rid] = (d, f)
    return out


def all_assertions(root='.'):
    """Every assertion, each with `_source` (the file's id, or None for a person file) and
    `_sources` (all source ids that support it)."""
    out = []
    for sid, (d, f) in raw_records('sources', root).items():
        for a in d.get('assertions') or []:
            a = dict(a)
            a['_source'] = sid
            a['_sources'] = [sid] + [x for x in ids_in(a.get('sources')) if x != sid]
            a['_file'] = f
            out.append(a)
    for pid, (d, f) in raw_records('people', root).items():
        for a in d.get('assertions') or []:
            a = dict(a)
            a.setdefault('persons', [pid])
            a['_source'] = None
            a['_sources'] = ids_in(a.get('sources'))
            a['_file'] = f
            out.append(a)
    return out


def persons_of(a):
    return ids_in(a.get('persons') or a.get('person'))


# ----------------------------------------------------------------------------- timelines
def _cell(s):
    return str(s or '').replace('|', '/').replace('\n', ' ').strip()


def assertion_text(a):
    v = a.get('value')
    if v:
        return str(v)
    t = str(a.get('type') or 'event').replace('_', ' ').capitalize()
    rec = a.get('as_recorded')
    return f'{t}: {rec}' if rec else t


def timeline_table(pid, assertions):
    rows = [a for a in assertions if pid in persons_of(a) and a.get('timeline', True) is not False
            and (a.get('date') or a.get('value'))]
    rows.sort(key=lambda a: (date_key(a.get('date')), str(a.get('date') or '')))
    if not rows:
        return ''
    lines = ['| Date | Event | Place | Source | Confidence |', '| --- | --- | --- | --- | --- |']
    for a in rows:
        src = ', '.join(a['_sources']) or _cell(a.get('source_note')) or 'unsourced'
        # confidence_note is about how the record was judged, so it shows on the source's page
        # and not on the person's (METHODOLOGY.md, "The person's story, not the research")
        c = str(a.get('confidence') or '')
        lines.append('| ' + ' | '.join(_cell(x) for x in (a.get('date'), assertion_text(a), a.get('place'),
                                                             src, c)) + ' |')
    return '\n'.join(lines) + '\n'


def insert_timeline(body, table):
    """Put the generated table under '## Timeline', adding the heading if it is missing."""
    if not table:
        return body
    m = re.search(r'^##\s+Timeline\s*$', body, re.M)
    if m:
        nxt = re.search(r'^##\s', body[m.end():], re.M)
        end = m.end() + nxt.start() if nxt else len(body)
        keep = body[m.end():end].strip()
        # anything already written under the heading (notes, not tables) stays after the table
        keep = '\n'.join(l for l in keep.split('\n') if not l.strip().startswith('|')).strip()
        return body[:m.end()] + '\n\n' + table + ('\n' + keep + '\n' if keep else '') + '\n' + body[end:]
    m = re.search(r'^##\s', body, re.M)
    pos = m.start() if m else len(body)
    return body[:pos].rstrip() + '\n\n## Timeline\n\n' + table + '\n' + body[pos:]


# ----------------------------------------------------------------------------- compat loaders
def load_families(root='.'):
    notes = _narratives(os.path.join(root, 'families', 'F*.md'))
    out = {}
    for fid, (d, f) in raw_records('families', root).items():
        d = dict(d)
        kids = ids_in(d.get('children'))
        note = _body(notes.get(fid)).strip()
        extra = d.get('children_unlinked') or []
        line = 'children: ' + ', '.join(kids + [str(x) for x in extra])
        d['_body'] = line + ('\n\n' + note if note else '') + '\n'
        d['_file'] = notes.get(fid) or f
        d['_data'] = f
        d['_raw'] = open(f, encoding='utf-8').read() + '\n' + d['_body']
        d['_time'] = git_time(f)
        out[fid] = d
    return out


def load_people(root='.', families=None, assertions=None):
    families = families if families is not None else load_families(root)
    assertions = assertions if assertions is not None else all_assertions(root)
    notes = _narratives(os.path.join(root, 'people', 'P*.md'))
    famc, fams = {}, {}
    for fid, fam in families.items():
        for k in ('husband', 'wife'):
            for p in ids_in(fam.get(k)):
                fams.setdefault(p, []).append(fid)
        for c in ids_in(fam.get('children')):
            famc.setdefault(c, []).append(fid)
    out = {}
    for pid, (d, f) in raw_records('people', root).items():
        d = dict(d)
        d['family_as_child'] = famc.get(pid, [])
        d['family_as_spouse'] = fams.get(pid, [])
        body = _body(notes.get(pid))
        if not body.strip():
            body = f'# {d.get("given", "")} {d.get("surname", "")}\n'
        d['_body'] = insert_timeline(body, timeline_table(pid, assertions))
        d['_file'] = notes.get(pid) or f
        d['_data'] = f
        d['_raw'] = open(f, encoding='utf-8').read() + '\n' + d['_body']
        d['_time'] = max(git_time(f), git_time(notes[pid]) if pid in notes else 0)
        out[pid] = d
    return out


def load_sources(root='.'):
    notes = _narratives(os.path.join(root, 'sources', 'S*.md'))
    out = {}
    for sid, (d, f) in raw_records('sources', root).items():
        d = dict(d)
        # the old `facts:` shape, which the site builder and the privacy scrubber read
        facts = []
        for a in d.get('assertions') or []:
            for p in persons_of(a) or ['new']:
                facts.append({'person': p, 'fact': a.get('type'), 'date': a.get('date'),
                              'place': a.get('place'), 'value': a.get('as_recorded') or a.get('value'),
                              'confidence': a.get('confidence'), 'confidence_note': a.get('confidence_note')})
        d['facts'] = facts
        body = _body(notes.get(sid))
        if not body.strip():
            body = f'# {d.get("title") or sid}\n'
        d['_body'] = body
        d['_file'] = notes.get(sid) or f
        d['_data'] = f
        d['_raw'] = open(f, encoding='utf-8').read() + '\n' + body
        d['_time'] = git_time(f)
        out[sid] = d
    return out


def load_all(root='.'):
    fams = load_families(root)
    asr = all_assertions(root)
    return load_people(root, fams, asr), fams, load_sources(root), asr


def is_family(d):
    """Family knowledge: recollections and family tradition rather than a record."""
    t = ' '.join(str(d.get(k) or '') for k in ('type', 'title', 'id', 'information')).lower()
    return 'family' in t or 'authored' in t or 'recollection' in t or 'tradition' in t


FOLDERS = {'P': 'data/people', 'F': 'data/families', 'S': 'data/sources', 'Q': 'questions', 'PR': 'proofs', 'A': 'articles'}


def next_id(prefix, root='.'):
    """The next free id, one past the highest in use (gaps are never reused)."""
    used = [int(m.group(1)) for f in glob.glob(os.path.join(root, FOLDERS[prefix], '*'))
            if (m := re.match(prefix + r'(\d{4})\b', os.path.basename(f)))]
    return f'{prefix}{max(used, default=0) + 1:04d}'


def plain_ascii(s):
    """'Núñez' -> 'Nunez', for file names."""
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()


RECORD_URL = re.compile(r'https?://\S+')


def names_several_records(d):
    """True when a source looks like a bundle: a 'batch' title, or `records:` listing more than one."""
    if re.search(r'\bbatch\b', str(d.get('title') or ''), re.I):
        return True
    return isinstance(d.get('records'), list) and len({u for x in d['records'] for u in RECORD_URL.findall(str(x))}) > 1
