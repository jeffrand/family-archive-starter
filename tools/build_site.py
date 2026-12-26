#!/usr/bin/env python3
"""Build the family website from the archive.

Reads archive.yaml, data/ (through tools/archive.py), the narrative people/, families/ and
sources/ files, questions/, proofs/, articles/ and media/, and writes:

    python3 tools/build_site.py              # site/index.html: your own copy, everyone shown; open it in a browser
    python3 tools/build_site.py --website    # dist/: the folder to put online, living people treated as
                                             # website_living_people in archive.yaml says

Every person and source gets an article (infobox, lead, timeline, numbered references, "what
links here"), and there is a family tree and an ancestor map. Relationships are worked out in
the browser from whoever the visitor says they are.

Options: --living hide|limited|full overrides the setting; --out DIR; --no-stubs.
See docs/ARCHITECTURE.md for how it works and docs/PRIVACY.md for the three modes.
"""
import argparse, datetime, glob, html, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive  # noqa: E402  (loads data/*.yaml and the narrative files)
import articles as articles_mod  # noqa: E402  (family articles: articles/A####-slug.md)

import yaml

REPO_URL = ''                       # set from archive.yaml in build()
ID_RE = re.compile(r'\b(PR\d{4}|[PFSQ]\d{4})(?:-[a-z0-9][a-z0-9-]*[a-z0-9])?\b')


# --------------------------------------------------------------------------- parsing
def split_front_matter(text):
    m = re.match(r'---\s*\n(.*?)\n---\s*\n?(.*)', text, re.S)
    if not m:
        return '', text
    return m.group(1), m.group(2)


def parse_front(fm, path):
    try:
        d = yaml.safe_load(fm) or {}
    except yaml.YAMLError as e:
        raise SystemExit(f'{path}: the block between the --- lines is not valid YAML ({str(e).splitlines()[0]})')
    if not isinstance(d, dict):
        raise SystemExit(f'{path}: the block between the --- lines must be "key: value" lines')
    return d


def run_git(*args):
    try:
        r = subprocess.run(['git', *args], capture_output=True, text=True, timeout=120)
        return r.stdout if r.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''


def git_history_times():
    """Fallback: return ({id: added_utc_iso}, {id: updated_utc_iso}) from git when YAML omits created/updated."""
    out = run_git('log', '--no-merges', '--format=%H %ct', '--name-only', '--',
                  'people/', 'data/people/', 'sources/', 'data/sources/')
    added, updated = {}, {}
    cur_ts = None
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        hm = re.match(r'^([0-9a-f]{40}) (\d+)$', line)
        if hm:
            cur_ts = int(hm.group(2))
        elif cur_ts is not None:
            m = re.search(r'\b([PS]\d{4})\b', line)
            if m:
                rid = m.group(1)
                if rid not in added or cur_ts < added[rid]:
                    added[rid] = cur_ts
                if rid not in updated or cur_ts > updated[rid]:
                    updated[rid] = cur_ts
    fmt = lambda ts: datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    return ({k: fmt(v) for k, v in added.items()}, {k: fmt(v) for k, v in updated.items()})


def load_dir(pattern):
    """Return {id: record}; when two files share an id the most recently changed wins."""
    items = {}
    for f in sorted(glob.glob(pattern)):
        text = open(f, encoding='utf-8').read()
        fm, body = split_front_matter(text)
        d = parse_front(fm, f)
        base = os.path.basename(f)[:-3]
        m = re.match(r'(PR\d{4}|[A-Z]\d{4})', str(d.get('id') or '')) or re.match(r'(PR\d{4}|[A-Z]\d{4})', base)
        fid = m.group(1)
        d['_file'] = f
        d['_body'] = body
        d['_time'] = archive.git_time(f)
        d['_raw'] = text
        if fid in items:
            old = items[fid]
            keep, drop = (d, old) if d['_time'] >= old['_time'] else (old, d)
            print(f'warning: {fid} defined twice; using {keep["_file"]}, ignoring {drop["_file"]}', file=sys.stderr)
            items[fid] = keep
        else:
            items[fid] = d
    return items


def as_list(v):
    if v is None or v == 'unknown' or v == '':
        return []
    if isinstance(v, list):
        return [str(x) for x in v if x not in (None, 'unknown', '')]
    return [x.strip() for x in str(v).split(',') if x.strip() and x.strip() != 'unknown']


def pid(v):
    m = re.match(r'^(P\d{4})', str(v or ''))
    return m.group(1) if m else None


# --------------------------------------------------------------------------- markdown
def inline(s, linker):
    """Escape and render inline markdown, linking archive ids."""
    codes = []

    def keep(h):
        codes.append(h)
        return f'\x00{len(codes) - 1}\x00'

    s = re.sub(r'`([^`]+)`', lambda m: keep('<code>' + html.escape(m.group(1)) + '</code>'), s)
    def _img(m):
        alt, src = m.group(1), linker.url(m.group(2))
        img = f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(alt, quote=True)}" style="max-width:340px;max-height:440px;height:auto;border:1px solid #ccc;border-radius:4px;display:block;margin:8px 0 4px">'
        if alt:
            return keep(f'<figure style="margin:10px 0">{img}<figcaption class="muted" style="font-size:12px">{html.escape(alt)}</figcaption></figure>')
        return keep(img)
    s = re.sub(r'!\[([^\]]*)\]\(((?:[^()\s]|\([^()\s]*\))+)\)', _img, s)
    s = re.sub(r'\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)', lambda m: keep(
        f'<a href="{html.escape(linker.url(m.group(2)), quote=True)}"{linker.ext(m.group(2))}>{html.escape(m.group(1))}</a>'), s)
    s = re.sub(r'(?<![\w"=(])(https?://[^\s<>|)\]]+[^\s<>|)\].,;:])', lambda m: keep(
        f'<a href="{html.escape(m.group(1), quote=True)}" target="_blank" rel="noopener" class="ext">{html.escape(linker.short_url(m.group(1)))}</a>'), s)
    s = ID_RE.sub(lambda m: keep(linker.id_link(m.group(1), m.group(0))), s)
    s = html.escape(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<i>\1</i>', s)
    s = re.sub(r'(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])', r'<i>\1</i>', s)
    return re.sub(r'\x00(\d+)\x00', lambda m: codes[int(m.group(1))], s)


def date_key(s):
    s = s or ''
    m = re.search(r'(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?', s)
    if not m:
        return (9999, 99, 99)
    y, mo, d = int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0)
    if re.search(r'before', s, re.I):
        return (y - 1, 99, 99)
    return (y, mo, d)


def md_to_html(md, linker, sort_timeline=True):
    """Small Markdown renderer: headings, tables, lists, paragraphs. Returns (html, headings)."""
    lines = md.split('\n')
    out, heads, i, section = [], [], 0, ''
    para = []

    def flush_para():
        if para:
            out.append('<p>' + inline(' '.join(para), linker) + '</p>')
            para.clear()

    while i < len(lines):
        line = lines[i]
        st = line.strip()
        if not st:
            flush_para(); i += 1; continue
        m = re.match(r'^(#{1,6})\s+(.*)$', st)
        if m:
            flush_para()
            lvl = len(m.group(1))
            text = m.group(2).strip()
            section = text
            if lvl == 1:
                i += 1; continue           # the page title is built separately
            anchor = 'sec-' + re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
            heads.append((lvl, text, anchor))
            out.append(f'<h{lvl} id="{anchor}">{inline(text, linker)}</h{lvl}>')
            i += 1; continue
        if st.startswith('|'):
            flush_para()
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            if len(rows) >= 2 and all(re.match(r'^:?-{2,}:?$', c) for c in rows[1] if c):
                header, body = rows[0], rows[2:]
            else:
                header, body = None, rows
            body = [r for r in body if any(c and not re.match(r'^\(no records yet\)$', c) for c in r)]
            if sort_timeline and header and header[0].lower() == 'date':
                body = sorted(body, key=lambda r: date_key(r[0] if r else ''))
            if not body:
                out.append('<p class="muted">No entries yet.</p>')
                continue
            cls = ' class="wikitable timeline"' if header and header[0].lower() == 'date' else ' class="wikitable"'
            t = [f'<div class="tablewrap"><table{cls}>']
            if header:
                t.append('<tr>' + ''.join(f'<th>{inline(c, linker)}</th>' for c in header) + '</tr>')
            for r in body:
                cells = []
                for j, c in enumerate(r):
                    col = header[j].lower() if header and j < len(header) else ''
                    if col == 'confidence':
                        cells.append(f'<td>{conf_badge(c)}</td>')
                    elif col == 'date':
                        cells.append(f'<td class="nowrap">{inline(c, linker)}</td>')
                    else:
                        cells.append(f'<td>{inline(c, linker)}</td>')
                t.append('<tr>' + ''.join(cells) + '</tr>')
            t.append('</table></div>')
            out.append(''.join(t))
            continue
        if re.match(r'^(\s*)([-*]|\d+\.)\s+', line):
            flush_para()
            ordered = bool(re.match(r'^\s*\d+\.', line))
            items = []
            while i < len(lines) and lines[i].strip():
                mm = re.match(r'^\s*([-*]|\d+\.)\s+(.*)$', lines[i])
                if mm:
                    items.append(mm.group(2))
                elif items:
                    items[-1] += ' ' + lines[i].strip()
                i += 1
            tag = 'ol' if ordered else 'ul'
            out.append(f'<{tag}>' + ''.join(f'<li>{inline(x, linker)}</li>' for x in items) + f'</{tag}>')
            continue
        if re.match(r'^\(Written once .*\)$', st) or st in ('Notes: -', 'Findings: -'):
            i += 1; continue
        mm = re.match(r'^(Notes|Findings|Plan|Status|Children|Still to do|Next):\s*(.*)$', st)
        if mm:
            flush_para()
            out.append(f'<p><b>{mm.group(1)}:</b> {inline(mm.group(2), linker)}</p>')
            i += 1; continue
        para.append(st)
        i += 1
    flush_para()
    keep = []
    for j, h in enumerate(out):
        mh = re.match(r'<h(\d) id="([^"]+)"', h)
        if mh:
            nxt = next((x for x in out[j + 1:] if x), None)
            mn = re.match(r'<h(\d)', nxt or '')
            if nxt is None or (mn and int(mn.group(1)) <= int(mh.group(1))):
                heads = [x for x in heads if x[2] != mh.group(2)]
                continue
        keep.append(h)
    return '\n'.join(keep), heads


def conf_badge(c):
    c0 = (c or '').strip()
    low = c0.lower()
    if not c0:
        return ''
    kind = 'proven' if low.startswith('proven') else 'probable' if low.startswith('probable') else \
        'conflict' if 'conflict' in low else 'family' if 'family' in low else 'other'
    return f'<span class="badge b-{kind}">{html.escape(c0)}</span>'


# --------------------------------------------------------------------------- site model
class Linker:
    def __init__(self, ids, media_base, withheld=()):
        self.ids = ids
        self.withheld = withheld        # living people, and sources about them, left out of this build
        self.media_base = media_base

    def _kind(self, i):
        return ('person' if i.startswith('P') and not i.startswith('PR') else
                'source' if i.startswith('S') else 'family' if i.startswith('F') else
                'proof' if i.startswith('PR') else 'question')

    def id_link(self, i, shown):
        kind = self._kind(i)
        if i in self.withheld:
            return '<span class="muted">withheld</span>'
        if i not in self.ids:
            return f'<span class="idref missing" title="not in archive">{html.escape(shown)}</span>'
        label = self.ids[i]
        t = html.escape(label, quote=True)
        return f'<a class="idref k-{kind}" href="#/{kind}/{i}" title="{t}">{html.escape(i)}</a>'

    def url(self, u):
        if u.startswith('../media/'):
            return self.media_base + u[len('../media/'):]
        if u.startswith('media/'):
            return self.media_base + u[len('media/'):]
        if not u.startswith(('http://', 'https://', 'mailto:', '#')):
            m = re.match(r'^(?:\.\./)?(?:[a-z]+/)?(PR\d{4}|[PFSQ]\d{4})(?:(?:-[^/#]+)?\.md(?:#.*)?)?$', u)
            if m and m.group(1) in self.ids:
                rid = m.group(1)
                return f'#/{self._kind(rid)}/{rid}'
        if re.match(r'^[a-z]+/[^:]+\.md$', u):
            return REPO_URL + u if REPO_URL else '#/'
        return u

    def ext(self, u):
        resolved = self.url(u)
        return ' target="_blank" rel="noopener" class="ext"' if not resolved.startswith('#') else ''

    @staticmethod
    def short_url(u):
        m = re.match(r'https?://(?:www\.)?([^/]+)(/.*)?', u)
        if not m:
            return u
        host, path = m.group(1), m.group(2) or ''
        return host + (path[:38] + '…' if len(path) > 40 else path)


def year_of(s):
    m = re.search(r'(\d{4})', str(s or ''))
    return int(m.group(1)) if m else None


def event_from(d, key):
    v = d.get(key)
    if not isinstance(v, dict):
        v = (d.get('conclusions') or {}).get(key) if isinstance(d.get('conclusions'), dict) else None
    if not isinstance(v, dict):
        return None
    date = str(v.get('date') or '').strip()
    place = str(v.get('place') or '').strip()
    if date.lower() == 'unknown':
        date = ''
    if place.lower() == 'unknown':
        place = ''
    if not date and not place:
        return None
    return {'date': date, 'place': place, 'confidence': str(v.get('confidence') or ''),
            'sources': [str(x)[:5] for x in as_list(v.get('sources'))]}


def timeline_rows(body):
    rows = []
    for line in body.split('\n'):
        if line.strip().startswith('|'):
            c = [x.strip() for x in line.strip().strip('|').split('|')]
            if len(c) >= 2 and not all(re.match(r'^:?-{3,}:?$', x) for x in c if x) and c[0].lower() != 'date':
                rows.append(c + [''] * (5 - len(c)))
    return rows


def event_from_timeline(rows, words):
    best = None
    for r in rows:
        ev = r[1].lower()
        if any(re.match(w, ev) for w in words) and year_of(r[0]):
            conf = r[4].lower()
            score = (2 if conf.startswith('proven') else 1 if conf.startswith('probable') else 0,
                     len(r[0]))
            if best is None or score > best[0]:
                best = (score, {'date': r[0], 'place': r[2], 'confidence': r[4],
                                'sources': re.findall(r'S\d{4}', r[3])})
    return best[1] if best else None


def burial_from_timeline(rows):
    """Resting place: the cemetery named in a Buried/Interred row (dated or not), plus its place."""
    best = None
    for r in rows:
        ev = r[1]
        m = re.search(r'\b(buried|burial|interred|interment|entombed|inurned|ashes)\b', ev, re.I)
        if not m:
            continue
        tail = ev[m.end():]
        cm = re.search(r"((?:[A-Z][\w.'’-]*\s+){0,5}(?:Cemetery|Cem\.|Churchyard|Burying Ground|Burial Ground|Mausoleum|Memorial Park|Memorial Gardens|Necropolis))", tail) \
            or re.search(r"((?:[A-Z][\w.'’-]*\s+){0,5}(?:Cemetery|Churchyard|Burying Ground|Burial Ground|Mausoleum|Memorial Park|Memorial Gardens))", r[2])
        cem = cm.group(1).strip() if cm else ''
        place = r[2].strip()
        if cem and cem in place:
            label = place
        else:
            label = ', '.join(x for x in (cem, place) if x)
        if not label:
            continue
        conf = r[4].lower()
        score = (1 if cem else 0, 2 if conf.startswith('proven') else 1 if conf.startswith('probable') else 0)
        if best is None or score > best[0]:
            best = (score, {'date': r[0] if year_of(r[0]) else '', 'place': label, 'confidence': r[4],
                            'sources': re.findall(r'S\d{4}', r[3])})
    return best[1] if best else None


def merge_ev(structured, from_timeline):
    """Prefer the structured event, but fill a missing date or place from the timeline."""
    if not structured:
        return from_timeline
    if from_timeline and not structured['date']:
        out = dict(from_timeline)
        if structured['place'] and not out['place']:
            out['place'] = structured['place']
        return out
    return structured


def is_family_source(d):
    """Family knowledge: recollections and family tradition rather than a record."""
    if not d:
        return False
    t = ' '.join(str(d.get(k) or '') for k in ('type', 'title', 'id', 'information')).lower()
    return 'family' in t or 'authored' in t or 'recollection' in t or 'tradition' in t


MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
STREET = re.compile(r"(?<!sheet )(?<!page )(?<!ED )\b\d{1,5}[A-Za-z]?\s+(?:[NSEW]\.?\s+|North\s+|South\s+|East\s+|West\s+)?(?:[A-Z0-9][\w'.-]*\s+){0,4}?"
                    r"(?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Ct|Court|Blvd|Boulevard|Pl|Place|Way|Ter|Terrace|Pkwy|Parkway|Hwy|Highway|Cir|Circle|Trl|Trail|Pike)\b\.?")


def scrub_living_details(P, people, F, srcs, qs, proofs, pages, this_year):
    """Mode 'limited': keep every person, but withhold living people's exact birth dates
    (shown as the year) and street addresses from recent records."""
    living = [i for i, p in P.items() if p['private']]
    date_pats, name_pats = {}, set()
    for i in living:
        p = P[i]
        name_pats.add(re.escape(i))
        if p['name'] and len(p['name'].split()) > 1:
            name_pats.add(r'\s+'.join(re.escape(w) for w in p['name'].split()))
        first = p['given'].split()[0] if p['given'] else ''
        for sur in {p['surname'], p['married']} - {''}:
            if first and sur.lower() != 'unknown':
                name_pats.add(r'\b' + re.escape(first) + r'\b[^|\n]{0,25}?\b' + re.escape(sur) + r'\b')
        b = p['birth']
        m = re.match(r'(\d{4})-(\d{2})-(\d{2})', (b or {}).get('date', ''))
        if not m:
            continue
        y, mo, d = m.group(1), int(m.group(2)), int(m.group(3))
        mn = MONTHS[mo - 1]
        for v in (f'{y}-{mo:02d}-{d:02d}', f'{d} {mn} {y}', f'{d} {mn[:3]}\\.? {y}', f'{mn} {d},? {y}', f'{mn[:3]}\\.? {d},? {y}',
                  f'{d:02d} {mn[:3]} {y}', f'{mo}/{d}/{y}', f'{mo:02d}/{d:02d}/{y}'):
            date_pats[v] = y
        b['date'] = y
    drx = re.compile('|'.join(sorted(date_pats, key=len, reverse=True))) if date_pats else None
    nrx = re.compile('|'.join(sorted(name_pats, key=len, reverse=True)), re.I) if name_pats else None
    recent = re.compile(r'\b(19[7-9]\d|20[0-3]\d)\b')

    def fix(text, whole=False):
        if not text:
            return text
        text = str(text)
        if drx:
            text = drx.sub(lambda m: re.search(r'\d{4}', m.group(0)).group(0), text)
        blocks, cur = [], []
        for line in text.split('\n'):
            if line.strip().startswith('|') or not line.strip():
                if cur:
                    blocks.append('\n'.join(cur)); cur = []
                blocks.append(line)
            else:
                cur.append(line)
        if cur:
            blocks.append('\n'.join(cur))
        out = []
        for line in blocks:
            dated = re.sub(r'(accessed|retrieved|viewed)[^;)\n]*|20\d\d-\d\d-\d\d\s*$', '', line, flags=re.I)
            dated = STREET.sub('', dated)
            old = re.search(r'\b(1[5-8]\d\d|19[0-6]\d)\b', dated)
            if (whole and (not old or recent.search(dated))) or (recent.search(dated) and nrx and nrx.search(line)):
                line = STREET.sub('[street address withheld]', line)
            out.append(line)
        return '\n'.join(out)

    for i, d in people.items():
        own = i in living
        d['_body'] = fix(d['_body'], own)
        d['_raw'] = fix(d['_raw'], own)
    for d in list(srcs.values()) + list(qs.values()) + list(proofs.values()):
        about = any(isinstance(f, dict) and pid(f.get('person')) in living for f in (d.get('facts') or []))
        for k in ('_body', '_raw', 'transcription', 'citation', 'note', 'title'):
            if d.get(k):
                d[k] = fix(d[k], about)
        for f in d.get('facts') or []:
            if isinstance(f, dict):
                own = pid(f.get('person')) in living
                f['value'] = fix(f.get('value'), own)
                if own and f.get('fact') in ('birth', 'baptism') and year_of(f.get('date')):
                    f['date'] = str(year_of(f['date']))
    for d in pages:
        for k in ('title', 'summary', '_body'):
            if d.get(k):
                d[k] = fix(d[k])
    for f in F.values():
        f['note'] = fix(f['note'])


def add_stub_people(people, fams):
    """Give everyone named in a family's 'children:' line an entry, even before the
    research has made a person file for them. Stub ids look like F0017-3."""
    skip = re.compile(r'\?|\b(living|other|others|check|listed|unknown|unnamed|stepson|not named|nine|several)\b', re.I)
    for fid, f in fams.items():
        dad = pid(f.get('husband'))
        mom = pid(f.get('wife'))
        fam_sur = ''
        for x in (dad, mom):
            if x and x in people:
                fam_sur = re.sub(r'\s*\(.*?\)', '', str(people[x].get('surname') or '')).strip()
                if fam_sur and fam_sur.lower() != 'unknown':
                    break
        for line in f['_body'].split('\n'):
            m = re.match(r'^children:\s*(.*)$', line.strip(), re.I)
            if not m:
                continue
            parts, depth, cur = [], 0, ''
            for ch in m.group(1):
                depth += ch == '('
                depth -= ch == ')'
                if ch in ',;' and depth == 0:
                    parts.append(cur); cur = ''
                else:
                    cur += ch
            parts.append(cur)
            parts = [y for x in parts for y in re.split(r'\s+and\s+(?![^()]*\))', x)]
            n = 0
            for part in parts:
                part = part.strip()
                n += 1
                if not part or re.search(r'\bP\d{4}\b', part) or skip.search(part.split('(')[0]):
                    continue
                paren = ' '.join(re.findall(r'\(([^)]*)\)', part))
                name = re.split(r'\s+-\s+', re.sub(r'\(.*?\)', '', part))[0].strip()
                sex = 'F' if re.match(r'(daughter|sister)\b', name, re.I) else 'M' if re.match(r'(son|brother)\b', name, re.I) else 'U'
                name = re.sub(r'^(?:[a-z]+\s+)+', '', name).strip(' .')
                if not name or not name[0].isupper() or len(name.split()) > 5:
                    continue
                toks = name.split()
                suffix = ''
                if toks[-1].rstrip('.') in ('Jr', 'Sr', 'II', 'III', 'IV'):
                    suffix = toks.pop()
                married = ''
                pm = re.match(r'\s*([A-Z][a-z]+)\b', paren)
                if pm and not re.match(r'(Abt|About|Born|Died|Per|Before|After|Austria|Germany)', pm.group(1)):
                    married = pm.group(1)
                if fam_sur and fam_sur.lower() not in name.lower():
                    if len(toks) >= 3 and len(toks[-1]) > 2 and toks[-1][0].isupper() and not toks[-1].endswith('.'):
                        married = toks.pop()
                    surname = fam_sur
                else:
                    surname = toks.pop() if len(toks) > 1 else fam_sur
                given = ' '.join(toks)
                bm = re.search(r'(?:b\.|born)?\s*((?:c\.|abt|about|~)?\s*(?<![\dA-Z])(?:1[5-9]\d\d|20\d\d)(?:-\d{2}(?:-\d{2})?)?\b|\d{1,2} \w{3,9} (?:1[5-9]\d\d|20\d\d)|[A-Z][a-z]{2,8}\.? (?:1[5-9]\d\d|20\d\d))', paren)
                dm = re.search(r'd\.\s*([^,;)]+)', paren)
                birth = None
                if bm and not re.match(r'\s*d\.', paren):
                    birth = {'date': bm.group(1).strip(), 'place': '', 'confidence': 'family record', 'sources': f.get('sources') or []}
                note = re.sub(r'(?:b\.|born)?\s*(?:c\.|abt|about|~)?\s*\d{4}\S*', '', paren).strip(' ,;')
                sid = f'{fid}-{n}'
                body = (f'# {given} {surname}\n\n'
                        f'Named in the family record {fid} as "{part}". No person file has been created yet, '
                        f'so this entry has only what that record says.'
                        + (f'\n\nNotes: {note}' if note else '') + '\n')
                people[sid] = {
                    'id': sid, 'given': given, 'surname': surname, 'married_surname': married, 'suffix': suffix,
                    'sex': sex, 'living': 'unknown', 'birth': birth,
                    'death': {'date': dm.group(1).strip(), 'place': '', 'confidence': 'family record',
                              'sources': f.get('sources') or []} if dm else None,
                    'family_as_child': fid, 'family_as_spouse': [], '_stub': True,
                    '_file': f['_file'], '_body': body, '_raw': body + ' ' + ' '.join(str(x) for x in (f.get('sources') or [])), '_time': 0,
                }


def scrub_living(P, people, F, srcs, qs, proofs, arts, redact, this_year):
    """Mode 'hide': remove living people's details from every remaining page.

    Drops sources that are about a living person. In all other text, drops any paragraph,
    list item or timeline row that names a living person (by id or name) or records a birth
    in the last 100 years, and replaces any remaining bare first name with "a living relative"."""
    sp = lambda x: r'\s+'.join(re.escape(w) for w in x.split())
    pats, firsts = set(), set()
    kept_firsts = {P[i]['given'].split()[0].lower() for i in P if i not in redact and P[i]['given']}
    for i in redact:
        p = P[i]
        pats.add(re.escape(i))
        first = p['given'].split()[0] if p['given'] else ''
        for sur in {p['surname'], p['married']} - {''}:
            if first:
                pats.add(r'\b' + re.escape(first) + r'\b(?!\s\d)[^|\n]{0,40}?\b' + sp(sur) + r'\b')
        pats.add(sp(p['name']))
        if first and len(first) > 2 and first.lower() not in kept_firsts:
            firsts.add(re.escape(first))
    rx = re.compile('|'.join(sorted(pats, key=len, reverse=True)), re.I)
    rx_first = re.compile(r'(?<!\d\s)\b(' + '|'.join(sorted(firsts, key=len, reverse=True)) + r')\b(?!\s\d)') if firsts else None   # but not "20 June 1981"
    recent_birth = re.compile(r'\b(born|birth|b\.)', re.I)

    def bad(block, own=None):
        if rx.search(block):
            return True
        if recent_birth.search(block):
            for y in re.findall(r'\b(1[89]\d\d|20\d\d)\b', block):
                y = int(y)
                own_by = year_of((P[own]['birth'] or {}).get('date')) if own in P else None
                if y > this_year - 100 and y != own_by:
                    return True
        return False

    def subfirst(t):
        return rx_first.sub('a living relative', t) if rx_first else t

    def clean(text, own=None):
        out, para = [], []

        def flush():
            if para:
                block = ' '.join(x.strip() for x in para)
                if not bad(block, own):
                    out.append(subfirst(block))
                para.clear()
        for line in text.split('\n'):
            st = line.strip()
            if not st or st.startswith(('|', '#', '- ', '* ')) or re.match(r'\d+\.\s', st):
                flush()
                if not st or st.startswith('# ') or not bad(line, own):
                    out.append(subfirst(line))
            else:
                para.append(line)
        flush()
        return '\n'.join(out)

    for sid in list(srcs):
        d = srcs[sid]
        facts = d.get('facts') or []
        about_living = any(isinstance(f, dict) and pid(f.get('person')) in redact for f in facts)
        if about_living or rx.search(str(d.get('title') or '')):
            del srcs[sid]
            continue
        d['_body'] = clean(d['_body'])
        for k in ('transcription', 'citation', 'note'):
            if d.get(k) and (rx.search(str(d[k])) or (rx_first and rx_first.search(str(d[k])))):
                d[k] = '(withheld: names a living person)'
        d['facts'] = [f for f in facts if not (isinstance(f, dict) and bad(str(f.get('value') or '')))]
        d['_raw'] = rx.sub('', d['_raw'])
    for coll in (people, qs, proofs):
        for i, d in coll.items():
            d['_body'] = clean(d['_body'], i if coll is people else None)
            d['_raw'] = rx.sub('', d['_raw'])
    for f in F.values():
        f['note'] = clean(f['note'])
        if f['husband'] in redact or f['wife'] in redact:
            f['marriage'] = {'date': '', 'place': ''}
    for aid in list(arts):
        a = arts[aid]
        if bad(str(a.get('title') or '')) or bad(str(a.get('summary') or '')):
            del arts[aid]
            continue
        a['title'], a['summary'] = subfirst(str(a.get('title') or '')), subfirst(str(a.get('summary') or ''))
        a['_body'] = clean(a.get('_body') or '')
        a['people'] = [x for x in archive.ids_in(a.get('people')) if x not in redact]
    return subfirst


def names_left(data, P, redact):
    """Last check before a 'hide' build is written: places where a living person's full name survives."""
    flat = lambda t: ' ' + re.sub(r'[^\w]+', ' ', t.lower()) + ' '
    shown = {flat(P[i]['name']) for i in P if i not in redact}
    names = {flat(P[i]['name']): i for i in redact if len(P[i]['name'].split()) > 1}
    names = {n: i for n, i in names.items() if n not in shown}
    found = []
    for part in ('people', 'sources', 'questions', 'proofs', 'families', 'articles', 'tree', 'labels'):
        for key, value in data[part].items():
            text = flat(re.sub(r'<[^>]+>', ' ', json.dumps(value, ensure_ascii=False)) if not isinstance(value, str) else value)
            found += [f'{names[n]} is named in {part}/{key}' for n in names if n in text]
    for m in data['media']:
        text = flat(m['file'] + ' ' + m['caption'])
        found += [f'{names[n]} is named in media file {m["file"]}' for n in names if n in text]
    return sorted(set(found))


def display_name(d):
    given = str(d.get('given') or '').strip()
    sur = str(d.get('surname') or '').strip()
    if given.lower() == 'unknown':
        given = ''
    if sur.lower() == 'unknown':
        sur = ''
    parts = [str(d.get('title') or '').strip(), given, sur, str(d.get('suffix') or '').strip()]
    name = ' '.join(p for p in parts if p)
    ms = str(d.get('married_surname') or '').strip()
    return name or 'Unknown', ms


# The website host (Cloudflare) refuses any single file over 25 MiB, so the website build keeps the
# two biggest parts of the data in separate files. site/index.html stays one self-contained page.
HOST_FILE_LIMIT = 25 * 1024 * 1024
DATA_FILE_SIZE = 8 * 1024 * 1024


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def _plain_text(s, max_len=190):
    t = re.sub(r'<[^>]+>', ' ', str(s or ''))
    t = html.unescape(t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s+([.,;:])', r'\1', t)
    if len(t) > max_len:
        t = t[:max_len - 1].rsplit(' ', 1)[0].rstrip('.,;:') + '…'
    return t


def _generate_og_assets(out_dir, stats, media_items, site_name='Family Archive', site_url=''):
    """Write favicon.svg and a 1200x630 branded og-default.jpg card into out_dir."""
    fav = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        '<rect width="64" height="64" rx="12" fill="#1b2a4a"/>'
        '<circle cx="32" cy="24" r="14" fill="none" stroke="#d4af6a" stroke-width="3"/>'
        '<path d="M32 38v16M22 46h20M26 24h12M32 18v12" stroke="#d4af6a" stroke-width="3" stroke-linecap="round"/>'
        '</svg>'
    )
    with open(os.path.join(out_dir, 'favicon.svg'), 'w', encoding='utf-8') as fh:
        fh.write(fav)

    try:
        from PIL import Image, ImageDraw, ImageFont, ImageOps
    except Exception:
        return False

    W, H = 1200, 630
    img = Image.new('RGB', (W, H), (247, 244, 236))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, 26, H], fill=(27, 42, 74))
    draw.rectangle([42, 28, W - 28, H - 28], outline=(212, 198, 170), width=2)

    def _font(paths, size):
        for p in paths:
            if os.path.isfile(p):
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    pass
        return ImageFont.load_default()

    serif_bold = [
        '/System/Library/Fonts/Supplemental/Georgia Bold.ttf',
        '/System/Library/Fonts/NewYork.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf',
    ]
    serif_reg = [
        '/System/Library/Fonts/Supplemental/Georgia.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
    ]
    sans_reg = [
        '/System/Library/Fonts/Helvetica.ttc',
        '/System/Library/Fonts/SFNS.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    ]

    f_kicker = _font(sans_reg, 22)
    f_title = _font(serif_bold, 62 if len(site_name) > 18 else 68)
    f_sub = _font(serif_reg, 27)
    f_stat = _font(sans_reg, 23)
    f_foot = _font(sans_reg, 20)

    portraits = []
    seen_p = set()
    for m in media_items:
        if m.get('kind') == 'photo' and 'portrait' in (m.get('file') or '').lower():
            fp = os.path.join('media', 'photos', m['file'])
            if os.path.isfile(fp) and fp not in seen_p:
                seen_p.add(fp)
                portraits.append(fp)
                if len(portraits) == 4:
                    break
    if len(portraits) < 4:
        for m in media_items:
            if m.get('kind') == 'photo':
                fp = os.path.join('media', 'photos', m['file'])
                if os.path.isfile(fp) and fp not in seen_p:
                    seen_p.add(fp)
                    portraits.append(fp)
                    if len(portraits) == 4:
                        break

    if portraits:
        gx, gy, tw, th, gap = 760, 74, 178, 228, 18
        for idx, fp in enumerate(portraits):
            try:
                im_p = Image.open(fp).convert('RGB')
                im_p = ImageOps.fit(im_p, (tw, th), method=Image.Resampling.LANCZOS, centering=(0.5, 0.25))
                cx = gx + (idx % 2) * (tw + gap)
                cy = gy + (idx // 2) * (th + gap)
                draw.rectangle([cx - 5, cy - 5, cx + tw + 5, cy + th + 5], fill=(255, 255, 255), outline=(196, 184, 160), width=2)
                img.paste(im_p, (cx, cy))
            except Exception:
                pass

    x0 = 78
    draw.text((x0, 96), 'GENEALOGY & FAMILY HISTORY', fill=(154, 118, 52), font=f_kicker)
    draw.text((x0, 138), site_name, fill=(27, 42, 74), font=f_title)
    draw.rectangle([x0, 234, x0 + 180, 239], fill=(184, 147, 74))

    sub_lines = [
        'Documented biographies, cited primary records,',
        'interactive family trees, and historic portraits.',
    ]
    for idx, line in enumerate(sub_lines):
        draw.text((x0, 266 + idx * 38), line, fill=(58, 66, 82), font=f_sub)

    stat_rows = [
        f"{stats.get('people', 0):,} people  ·  {stats.get('families', 0):,} families",
        f"{stats.get('sources', 0):,} cited sources  ·  {stats.get('media', 0):,} photographs",
    ]
    for idx, line in enumerate(stat_rows):
        draw.text((x0, 396 + idx * 36), line, fill=(27, 42, 74), font=f_stat)

    host_label = re.sub(r'^https?://', '', site_url or '').rstrip('/')
    if host_label:
        draw.text((x0, 536), host_label, fill=(110, 118, 130), font=f_foot)

    img.save(os.path.join(out_dir, 'og-default.jpg'), 'JPEG', quality=88, optimize=True)
    return True


def _write_meta_json(out_dir, data, default_meta, site_name='Family Archive'):
    """Write compact meta.json for Cloudflare Worker per-page Open Graph previews."""
    media_by_person = {}
    media_by_source = {}
    for m in data.get('media') or []:
        if m.get('kind') != 'photo':
            continue
        for pid in m.get('people') or []:
            media_by_person.setdefault(pid, []).append(m)
        for sid in m.get('sources') or []:
            media_by_source.setdefault(sid, []).append(m)

    p_meta = {}
    for pid, p in (data.get('people') or {}).items():
        photos = media_by_person.get(pid, [])
        main_p = next((m for m in photos if re.search(r'portrait', m.get('file') or '', re.I)), None) or (photos[0] if photos else None)
        bits = []
        if p.get('dates'):
            bits.append(p['dates'])
        if p.get('occupation'):
            bits.append(_plain_text(p['occupation'], 90))
        lead_txt = _plain_text(p.get('lead') or '', 150)
        if lead_txt:
            bits.append(lead_txt)
        elif p.get('birth'):
            bits.append('Born ' + _plain_text(p['birth'], 80))
        entry = {'t': p.get('name') or pid}
        if bits:
            entry['d'] = _plain_text(' · '.join(bits), 190)
        if main_p and main_p.get('href'):
            entry['i'] = main_p['href']
        p_meta[pid] = entry

    s_meta = {}
    for sid, s in (data.get('sources') or {}).items():
        entry = {'t': s.get('title') or sid}
        desc = _plain_text(s.get('citation') or s.get('body') or '', 190)
        if desc:
            entry['d'] = desc
        files = s.get('files') or []
        img_f = next((f['href'] for f in files if re.search(r'\.(jpe?g|png|webp)$', f.get('name') or '', re.I)), None)
        if not img_f and media_by_source.get(sid):
            img_f = media_by_source[sid][0].get('href')
        if img_f:
            entry['i'] = img_f
        s_meta[sid] = entry

    a_meta = {}
    for aid, a in (data.get('articles') or {}).items():
        entry = {'t': a.get('title') or aid}
        desc = _plain_text(a.get('summary') or '', 190)
        if desc:
            entry['d'] = desc
        for pid in a.get('people') or []:
            if pid in p_meta and p_meta[pid].get('i'):
                entry['i'] = p_meta[pid]['i']
                break
        a_meta[aid] = entry

    f_meta = {}
    for fid, f in (data.get('families') or {}).items():
        entry = {'t': f.get('title') or fid}
        m_info = f.get('marriage') or {}
        bits = []
        if m_info.get('date') and m_info.get('date') != 'unknown':
            bits.append('Married ' + m_info['date'])
        if m_info.get('place'):
            bits.append(m_info['place'])
        if bits:
            entry['d'] = _plain_text(' · '.join(bits), 190)
        f_meta[fid] = entry

    meta_obj = {
        'site_name': site_name,
        'default': default_meta,
        'stats': data.get('stats') or {},
        'p': p_meta,
        's': s_meta,
        'a': a_meta,
        'f': f_meta,
    }
    with open(os.path.join(out_dir, 'meta.json'), 'w', encoding='utf-8') as fh:
        fh.write(_json(meta_obj))


def write_page(tpl, data, out_dir, split=False, site_url=''):
    """Write index.html into out_dir. With split, people and sources go into OUT/data/*.js."""
    site_name = (data.get('site') or {}).get('name') or 'Family Archive'
    st = data.get('stats') or {}
    default_desc = (
        f"A family history archive of {st.get('people', 0):,} people, "
        f"{st.get('families', 0):,} families, {st.get('sources', 0):,} cited sources, "
        f"and {st.get('media', 0):,} historic photographs."
    )
    default_meta = {'t': site_name, 'd': default_desc, 'i': 'og-default.jpg'}
    base_url = site_url.rstrip('/')
    og_img = f'{base_url}/og-default.jpg' if base_url else 'og-default.jpg'
    og_url = f'{base_url}/' if base_url else ''
    meta_lines = [
        f'<title>{html.escape(site_name)}</title>',
        f'<meta name="description" content="{html.escape(default_desc, quote=True)}">',
        '<link rel="icon" type="image/svg+xml" href="favicon.svg">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{html.escape(site_name, quote=True)}">',
        f'<meta property="og:title" content="{html.escape(site_name, quote=True)}">',
        f'<meta property="og:description" content="{html.escape(default_desc, quote=True)}">',
        f'<meta property="og:image" content="{html.escape(og_img, quote=True)}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{html.escape(site_name, quote=True)}">',
        f'<meta name="twitter:description" content="{html.escape(default_desc, quote=True)}">',
        f'<meta name="twitter:image" content="{html.escape(og_img, quote=True)}">',
    ]
    if og_url:
        meta_lines.insert(7, f'<meta property="og:url" content="{html.escape(og_url, quote=True)}">')

    tags = []
    if split:
        _generate_og_assets(out_dir, st, data.get('media') or [], site_name=site_name, site_url=site_url)
        _write_meta_json(out_dir, data, default_meta, site_name=site_name)
        data = dict(data)
        shards = os.path.join(out_dir, 'data')
        os.makedirs(shards, exist_ok=True)
        for part in ('people', 'sources'):
            chunks, size = [[]], 0
            for key, value in data[part].items():
                item = _json(key) + ':' + _json(value)
                n = len(item.encode('utf-8'))
                if chunks[-1] and size + n > DATA_FILE_SIZE:
                    chunks.append([])
                    size = 0
                chunks[-1].append(item)
                size += n
            data[part] = {}
            for i, items in enumerate(chunks, 1):
                name = f'{part}-{i}.js'
                with open(os.path.join(shards, name), 'w', encoding='utf-8') as fh:
                    fh.write('(window.WIKI_DATA=window.WIKI_DATA||[]).push(["%s",{%s}]);\n' % (part, ','.join(items)))
                tags.append(f'<script src="data/{name}?v={re.sub("[^0-9]", "", data["built"])}"></script>')
    out = os.path.join(out_dir, 'index.html')
    base_tag = '<base href="/">' if split else ''
    page = (
        tpl.replace('<!--__BASE_TAG__-->', base_tag)
           .replace('<!--__META_TAGS__-->', '\n'.join(meta_lines))
           .replace('<!--__DATA_FILES__-->', '\n'.join(tags))
           .replace('/*__DATA__*/null', _json(data))
    )
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(page)
    if split and os.path.getsize(out) > HOST_FILE_LIMIT:
        raise SystemExit(f'{out} is over the 25 MiB limit of the website host; move more of the data into separate files')
    return out


def build(args):
    global REPO_URL
    os.chdir(args.root)
    cfg = archive.config()
    REPO_URL = str(cfg['repo_url']).rstrip('/') + '/blob/main/' if cfg['repo_url'] else ''
    if args.website:
        args.out, args.media_base, args.copy_media = args.out or 'dist', 'media/', True
    else:
        args.out, args.media_base, args.copy_media = args.out or 'site', '../media/', False
    mode = args.living or (cfg['website_living_people'] if args.website else 'full')
    people, fams, srcs, _ = archive.load_all()
    qs = load_dir('questions/Q*.md')
    proofs = load_dir('proofs/PR*.md')
    media = sorted(os.listdir('media')) if os.path.isdir('media') else []

    if not args.no_stubs:
        add_stub_people(people, fams)

    labels = {}
    P = {}
    for i, d in people.items():
        name, ms = display_name(d)
        living = d.get('living')
        living = 'true' if living is True or str(living).lower() == 'true' else \
            'false' if living is False or str(living).lower() == 'false' else 'unknown'
        rows = timeline_rows(d['_body'])
        birth = merge_ev(event_from(d, 'birth'), event_from_timeline(rows, [r'born', r'birth', r'baptized', r'christened']))
        death = merge_ev(event_from(d, 'death'), event_from_timeline(rows, [r'died', r'death']))
        years = [year_of(r[0]) for r in rows if year_of(r[0])]
        burial = merge_ev(event_from(d, 'burial'), burial_from_timeline(rows))
        h1 = re.search(r'^#\s+(.+)$', d['_body'], re.M)
        P[i] = {'id': i, 'name': name, 'married': ms, 'given': str(d.get('given') or ''),
                'surname': re.sub(r'\s*(\(.*?\)|,?\s+(Jr|Sr|II|III|IV)\.?$)', '', str(d.get('surname') or '')).strip(),
                'sex': str(d.get('sex') or 'U')[:1].upper(), 'living': living,
                'birth': birth, 'death': death, 'burial': burial,
                'aka': str(d.get('also_known_as') or ''), 'heading': h1.group(1).strip() if h1 else name,
                'file': d['_file'], 'parents': [], 'spouses': [], 'children': [], 'fams': [],
                'famc': None, 'first_year': min(years) if years else None}
        labels[i] = name
    for i, d in srcs.items():
        labels[i] = str(d.get('title') or os.path.basename(d['_file'])[6:-3].replace('-', ' ').capitalize())
    for i, d in qs.items():
        h = re.search(r'^#\s+(.+)$', d['_body'], re.M)
        labels[i] = h.group(1) if h else i
    for i, d in proofs.items():
        h = re.search(r'^#\s+(.+)$', d['_body'], re.M)
        labels[i] = h.group(1) if h else i

    # families: from family files plus people's family_as_child / family_as_spouse
    F = {}
    for i, d in fams.items():
        kids = set()
        # only the 'children:' line names children; grandchildren lines and notes are not parent-child links
        for line in d['_body'].split('\n'):
            if re.match(r'\s*children\s*:', line, re.I):
                for m in re.finditer(r'\bP\d{4}\b', line):
                    kids.add(m.group(0))
        mar = d.get('marriage') if isinstance(d.get('marriage'), dict) else {}
        F[i] = {'id': i, 'husband': pid(d.get('husband')), 'wife': pid(d.get('wife')),
                'children': kids, 'marriage': {'date': str(mar.get('date') or ''), 'place': str(mar.get('place') or '')},
                'note': d['_body'].strip(), 'sources': [str(x)[:5] for x in as_list(d.get('sources'))]}
    for i, d in people.items():
        for f in as_list(d.get('family_as_child')):
            if f in F:
                F[f]['children'].add(i)
        for f in as_list(d.get('family_as_spouse')):
            if f in F:
                fam = F[f]
                if i not in (fam['husband'], fam['wife']):
                    if P[i]['sex'] == 'F' and not fam['wife']:
                        fam['wife'] = i
                    elif not fam['husband']:
                        fam['husband'] = i
    for f in F.values():
        for k in ('husband', 'wife'):
            if f[k] and f[k] not in P:
                f[k] = None
        f['children'] = sorted((c for c in f['children'] if c in P and c not in (f['husband'], f['wife'])),
                               key=lambda c: (year_of((P[c]['birth'] or {}).get('date')) or 9999, c))
        for k in ('husband', 'wife'):
            if f[k]:
                P[f[k]]['fams'].append(f['id'])
        for c in f['children']:
            if P[c]['famc'] is None:
                P[c]['famc'] = f['id']
    for p in P.values():
        if p['famc']:
            f = F[p['famc']]
            p['parents'] = [x for x in (f['husband'], f['wife']) if x]
        for fid in p['fams']:
            f = F[fid]
            sp = f['wife'] if f['husband'] == p['id'] else f['husband']
            if sp and sp not in p['spouses']:
                p['spouses'].append(sp)
            for c in f['children']:
                if c not in p['children']:
                    p['children'].append(c)
    for f in F.values():
        labels[f['id']] = ' & '.join(P[x]['name'] for x in (f['husband'], f['wife']) if x) or f['id']

    # privacy
    arts = {k: a for k, a in articles_mod.load_articles('.').items() if not a.get('_error')}
    this_year = datetime.date.today().year

    def is_private(p):
        if p['living'] == 'true':
            return True
        if p['living'] == 'false' or p['death']:
            return False
        by = year_of((p['birth'] or {}).get('date')) or p['first_year']
        if by is None:      # no dates at all: a parent long dead, or a mother born long ago, settles it
            for x in p['parents']:
                born, died = (year_of((P[x][k] or {}).get('date')) for k in ('birth', 'death'))
                if (died and died < this_year - 101) or (born and born < this_year - 155 and P[x]['sex'] == 'F'):
                    return False
        return by is None or by > this_year - 100

    for p in P.values():
        p['private'] = is_private(p)
    redact = set(i for i, p in P.items() if p['private']) if mode == 'hide' else set()
    queue = {'_body': open('RESEARCH_QUEUE.md', encoding='utf-8').read() if os.path.isfile('RESEARCH_QUEUE.md') else ''}
    all_sources = set(srcs)
    if mode == 'limited':
        scrub_living_details(P, people, F, srcs, qs, proofs, [*arts.values(), queue], this_year)
    elif mode == 'hide':
        queue['_body'] = ''      # working notes: they name whoever is being researched
    for i in redact:
        labels[i] = 'Living person'
    if redact:
        subfirst = scrub_living(P, people, F, srcs, qs, proofs, arts, redact, this_year)
        for f in F.values():
            labels[f['id']] = ' & '.join(labels[x] for x in (f['husband'], f['wife']) if x) or f['id']
        for coll in (qs, proofs):
            for k in coll:
                labels[k] = subfirst(re.sub(r'\b(' + '|'.join(re.escape(P[x]['name']) for x in redact) + r')\b', 'a living relative', labels[k]))
        for k in [k for k in labels if re.match(r'S\d{4}$', k) and k not in srcs]:
            del labels[k]

    linker = Linker(labels, args.media_base, redact | (all_sources - set(srcs)))

    # backlinks
    backlinks = {}
    for coll in (people, srcs, qs, proofs, fams):
        for i, d in coll.items():
            if i in redact:
                continue
            for m in set(x.group(1) for x in ID_RE.finditer(d['_raw'])):
                if m != i:
                    backlinks.setdefault(m, set()).add(i)

    # family articles (articles/A####-slug.md): front matter + Markdown with [S####] citations
    for aid, a in arts.items():
        labels[aid] = str(a.get('title') or aid)
        for m in set(x.group(1) for x in ID_RE.finditer(a.get('_body', '') + ' ' + ' '.join(archive.ids_in(a.get('people'))))):
            if m not in redact:
                backlinks.setdefault(m, set()).add(aid)

    # ----- render person pages
    def dates_of(p):
        b = year_of((p['birth'] or {}).get('date'))
        d = year_of((p['death'] or {}).get('date'))
        if b and d:
            return f'{b}–{d}'
        if b:
            return f'b. {b}' if p['living'] != 'false' and not p['death'] else f'{b}–?'
        if d:
            return f'd. {d}'
        return ''

    def plink(i, extra=''):
        if i in redact:
            return '<span class="muted">Living person</span>'
        p = P[i]
        dt = dates_of(p)
        return f'<a href="#/person/{i}">{html.escape(p["name"])}</a>' + (f' <span class="muted">({dt})</span>' if dt and extra != 'nodate' else '')

    def ev_html(e):
        if not e:
            return ''
        parts = []
        if e['date']:
            parts.append(html.escape(e['date']))
        if e['place']:
            parts.append(html.escape(e['place']))
        s = '<br>'.join(parts)
        if e.get('confidence'):
            s += ' ' + conf_badge(e['confidence'].split('#')[0].strip())
        return s

    git_added, git_updated = git_history_times()
    people_out = {}
    for i, p in P.items():
        if i in redact:
            continue
        d = people[i]
        # [S0003, S0004] in the text becomes footnotes, so drop the brackets and commas
        body_md = re.sub(r'\[((?:S\d{4}(?:\s*[,;]\s*)?)+)\](?!\()', lambda m: ''.join(re.findall(r'S\d{4}', m.group(1))), d['_body'])
        body_html, heads = md_to_html(re.sub(r'(?<=\d)(?=S\d{4})', ' ', body_md), linker)
        # lead section = content before first h2
        lead_body, rest = body_html, ''
        mpos = re.search(r'<h2 ', body_html)
        if mpos:
            lead_body, rest = body_html[:mpos.start()], body_html[mpos.start():]
        # generated lead sentence
        pron = 'He' if p['sex'] == 'M' else 'She' if p['sex'] == 'F' else 'They'
        verb = 'was' if (p['living'] == 'false' or p['death']) else 'is'
        sent = f'<b>{html.escape(p["name"])}</b>'
        if p['married'] and p['married'] not in p['name']:
            sent += f' (married name {html.escape(p["married"])})'
        bits = []
        if p['birth']:
            bits.append('born ' + html.escape(' '.join(x for x in (p['birth']['date'], ('in ' + p['birth']['place']) if p['birth']['place'] else '') if x)))
        if p['death']:
            bits.append('died ' + html.escape(' '.join(x for x in (p['death']['date'], ('in ' + p['death']['place']) if p['death']['place'] else '') if x)))
        if bits:
            sent += ' (' + '; '.join(bits) + ')'
        child_word = {'M': 'son', 'F': 'daughter'}.get(p['sex'], 'child')
        if p['parents']:
            sent += f' {verb} the {child_word} of ' + ' and '.join(plink(x, 'nodate') for x in p['parents'])
        sent += '.'
        if p['spouses']:
            sp = []
            for fid in p['fams']:
                f = F[fid]
                s = f['wife'] if f['husband'] == i else f['husband']
                if not s:
                    continue
                md = f['marriage']['date']
                sp.append(plink(s, 'nodate') + (f' in {html.escape(md)}' if md and md != 'unknown' else ''))
            if sp:
                sent += f' {pron} married ' + '; and '.join(sp) + '.'
        if p['children']:
            n = len([c for c in p['children']])
            sent += f' Records name {n} {"child" if n == 1 else "children"}.'
        lead = f'<p class="leadsent" data-pron="{pron}" data-verb="{verb}">{sent}</p>' + lead_body
        # siblings
        sibs = []
        if p['famc']:
            sibs = [c for c in F[p['famc']]['children'] if c != i]
        # references: every S id cited on the page
        cited = []
        for m in re.finditer(r'\bS\d{4}', d['_raw']):
            if m.group(0) not in cited:
                cited.append(m.group(0))
        for e in (p['birth'], p['death'], p['burial']):
            for sid in (e or {}).get('sources', []):
                if sid not in cited:
                    cited.insert(0, sid)
        cited = [c for c in cited if c in srcs]
        refs = [{'id': s, 'title': labels.get(s, s), 'citation': str(srcs[s].get('citation') or '') if s in srcs else '',
                 'url': str(srcs[s].get('url') or '').split('  #')[0] if s in srcs else '',
                 'family': is_family_source(srcs.get(s))} for s in cited]
        refnum = {r['id']: n + 1 for n, r in enumerate(refs)}

        def cite(m):
            sid = m.group(1)
            n = refnum.get(sid)
            if not n:
                return m.group(0)
            fam = ' fam' if refs[n - 1]['family'] else ''
            return f'<sup class="cite{fam}"><a href="#/source/{sid}" title="{html.escape(labels.get(sid, sid), quote=True)}">[{n}]</a></sup>'

        cite_re = re.compile(r'<a class="idref k-source" href="#/source/(S\d{4})"[^>]*>[^<]*</a>')
        lead = cite_re.sub(cite, lead)
        rest = cite_re.sub(cite, rest)

        def ev_cited(e):
            h = ev_html(e)
            if h:
                for x in (e.get('sources') or []):
                    if x in refnum:
                        fam = ' fam' if refs[refnum[x] - 1]['family'] else ''
                        h += f'<sup class="cite{fam}"><a href="#/source/{x}">[{refnum[x]}]</a></sup>'
            return h
        cats = []
        if p['surname']:
            cats.append(p['surname'])
        by = year_of((p['birth'] or {}).get('date'))
        if by:
            cats.append(f'Born in the {by // 100 + 1}{"st" if by // 100 + 1 == 21 else "th"} century')
        if p['private']:
            cats.append('Living or possibly living')
        def field_html(k):
            v = d.get(k)
            if not v:
                return ''
            if isinstance(v, list):
                return '<br>'.join(cite_re.sub(cite, inline(str(x), linker)) for x in v if x)
            return cite_re.sub(cite, inline(str(v), linker))

        p_created = str(people[i].get('created') or git_added.get(i, '')).strip()
        p_updated = str(people[i].get('updated') or p_created or git_updated.get(i, '')).strip()
        # If a newer source assertion mentions this person, reflect that source's creation time
        for a_sid in {s for r in refs for s in ([r['id']] if r.get('id') else [])}:
            sc = str(srcs.get(a_sid, {}).get('created') or '').strip()
            if sc and (not p_updated or sc > p_updated):
                p_updated = sc

        people_out[i] = {
            'id': i, 'name': p['name'], 'heading': p['heading'], 'sex': p['sex'], 'living': p['living'],
            'private': p['private'], 'married': p['married'], 'aka': p['aka'], 'dates': dates_of(p),
            'birth': ev_cited(p['birth']), 'death': ev_cited(p['death']), 'burial': ev_cited(p['burial']),
            'occupation': field_html('occupation'), 'education': field_html('education'),
            'religion': field_html('religion'), 'church': field_html('church'), 'military': field_html('military'),
            'parents': p['parents'], 'spouses': p['spouses'],
            'children': p['children'], 'siblings': sibs, 'famc': p['famc'], 'fams': p['fams'],
            'lead': lead, 'body': rest, 'toc': [h for h in heads if h[0] == 2],
            'refs': refs, 'cats': cats, 'file': p['file'],
            'backlinks': sorted(b for b in backlinks.get(i, []) if not b.startswith('F')),
            'surname': p['surname'], 'by': by, 'stub': bool(people[i].get('_stub')),
            'bdate': (p['birth'] or {}).get('date', ''), 'ddate': (p['death'] or {}).get('date', ''),
            'added': p_created, 'updated': p_updated,
        }

    # ----- sources
    def media_for(sid):
        return [m for m in media if m.startswith(sid) and not m.startswith('.')]

    sources_out = {}
    for i, d in srcs.items():
        meta = []
        for k in ('type', 'information', 'evidence', 'repository', 'accessed', 'provided_by', 'found_via', 'pages', 'note', 'media_status'):
            if d.get(k):
                meta.append((k.replace('_', ' ').capitalize(), inline(str(d[k]), linker)))
        urls = []
        seen_urls = set()
        for k in ('url', 'record_url', 'record_urls', 'index_url', 'url_2', 'url_1910', 'image', 'image_urls', 'findagrave'):
            v = d.get(k)
            label = k.rstrip('s').replace('_', ' ') if k in ('record_urls', 'image_urls') else k.replace('_', ' ')
            for u in (v if isinstance(v, list) else [v]):
                raw_u = str(u).split('  #')[0].strip() if u else ''
                if raw_u and raw_u not in seen_urls:
                    seen_urls.add(raw_u)
                    urls.append((label, inline(raw_u, linker)))
        for u in as_list(d.get('records')) if isinstance(d.get('records'), list) else []:
            raw_u = str(u).strip()
            if raw_u and raw_u not in seen_urls:
                seen_urls.add(raw_u)
                urls.append(('record', inline(raw_u, linker)))
        files = media_for(i)
        img = d.get('image_file')
        facts = []
        for f in d.get('facts') or []:
            if isinstance(f, dict):
                per = pid(f.get('person'))
                if per in redact:
                    continue
                val = str(f.get('value') or '')
                if f.get('confidence_note'):   # how the record was judged: shown here, not on the person's page
                    val += f' (Assessment: {f["confidence_note"]})'
                facts.append({'person': per, 'fact': str(f.get('fact') or ''), 'date': str(f.get('date') or ''),
                              'place': str(f.get('place') or ''), 'value': inline(val, linker)})
            else:
                facts.append({'person': None, 'fact': '', 'date': '', 'place': '', 'value': inline(str(f), linker)})
        body_html, _ = md_to_html(d['_body'], linker)
        bl = sorted(b for b in backlinks.get(i, []) if b not in redact)
        s_created = str(d.get('created') or git_added.get(i, '')).strip()
        s_updated = str(d.get('updated') or s_created or git_updated.get(i, '')).strip()
        sources_out[i] = {
            'id': i, 'title': labels[i], 'citation': inline(str(d.get('citation') or ''), linker),
            'meta': meta, 'urls': urls, 'files': [{'name': f, 'href': args.media_base + f} for f in files],
            'transcription': str(d.get('transcription') or ''), 'facts': facts, 'body': body_html,
            'backlinks': bl, 'file': d['_file'], 'type': str(d.get('type') or ''), 'family': is_family_source(d),
            'added': s_created, 'updated': s_updated,
            'link_status': str(d.get('link_status') or ''),
            'open_reason': str(d.get('open_reason') or ''),
        }

    def simple_pages(coll, kind):
        out = {}
        for i, d in coll.items():
            body_html, _ = md_to_html(d['_body'], linker, sort_timeline=False)
            out[i] = {'id': i, 'title': labels[i], 'status': str(d.get('status') or ''), 'body': body_html,
                      'file': d['_file'], 'backlinks': sorted(b for b in backlinks.get(i, []) if b not in redact)}
        return out

    # ----- articles
    articles_out = {}
    for aid, a in arts.items():
        body = a.get('_body', '')
        body = re.sub(r'\]\((P\d{4})\)', r'](#/person/\1)', body)
        body = re.sub(r'\]\((F\d{4})\)', r'](#/family/\1)', body)
        body = re.sub(r'\]\((S\d{4})\)', r'](#/source/\1)', body)
        body = re.sub(r'\]\((A\d{4})\)', r'](#/article/\1)', body)
        cited = []

        def _cites(m):
            ids = re.findall(r'S\d{4}', m.group(0))
            ids = [x for x in ids if x in srcs]
            for x in ids:
                if x not in cited:
                    cited.append(x)
            return ''.join(f'@@CITE{x}@@' for x in ids)
        body = re.sub(r'\[(?:S\d{4}(?:\s*[,;]\s*)?)+\]', _cites, body)
        a_html, a_heads = md_to_html(body, linker, sort_timeline=False)
        a_refs = [{'id': x, 'title': labels.get(x, x),
                   'citation': str(srcs[x].get('citation') or '') if x in srcs else '',
                   'url': str(srcs[x].get('url') or '').split('  #')[0] if x in srcs else '',
                   'family': articles_mod.is_family_source(srcs.get(x) or {})} for x in cited]
        a_num = {r['id']: n + 1 for n, r in enumerate(a_refs)}

        def _sup(m):
            x = m.group(1)
            r = a_refs[a_num[x] - 1]
            fam = ' fam' if r['family'] else ''
            return (f'<sup class="cite{fam}"><a href="#/source/{x}" title="{html.escape(r["title"], quote=True)}">'
                    f'[{a_num[x]}]</a></sup>')
        a_html = re.sub(r'@@CITE(S\d{4})@@', _sup, a_html)
        a_people = [x for x in archive.ids_in(a.get('people')) if x in people_out]
        mentioned = [x for x in dict.fromkeys(re.findall(r'#/person/(P\d{4})', a_html)) if x in people_out]
        articles_out[aid] = {
            'id': aid, 'title': labels[aid], 'type': str(a.get('type') or ''),
            'type_label': articles_mod.TYPES.get(str(a.get('type') or ''), str(a.get('type') or '')),
            'line': str(a.get('line') or ''), 'summary': inline(str(a.get('summary') or ''), linker),
            'people': a_people, 'mentioned': mentioned, 'body': a_html,
            'toc': [h for h in a_heads if h[0] == 2], 'refs': a_refs,
            'written': str(a.get('written') or ''), 'reviewed': str(a.get('reviewed') or ''),
            'file': a['_file'], 'order': int(a.get('order') or 50),
            'words': len(re.sub(r'\[[^\]]*\]|\([^)]*\)', '', a.get('_body', '')).split()),
        }

    questions_out = simple_pages(qs, 'question')
    proofs_out = simple_pages(proofs, 'proof')
    families_out = {}
    for i, f in F.items():
        if (f['husband'] in redact or not f['husband']) and (f['wife'] in redact or not f['wife']) and redact:
            continue
        note_html, _ = md_to_html(re.sub(r'^children:\s*', '**Children:** ', f['note'], flags=re.M), linker)
        families_out[i] = {'id': i, 'title': labels[i], 'husband': f['husband'] if f['husband'] not in redact else None,
                           'wife': f['wife'] if f['wife'] not in redact else None,
                           'children': [c for c in f['children'] if c not in redact],
                           'marriage': f['marriage'], 'note': note_html, 'sources': f['sources']}

    # tree data (compact)
    tree = {}
    for i, p in P.items():
        if i in redact:
            tree[i] = {'n': 'Living person', 's': p['sex'], 'd': '', 'pv': 1,
                       'p': [x for x in p['parents']], 'f': [], 'c': [c for c in p['children']]}
            continue
        tree[i] = {'n': p['name'], 's': p['sex'], 'd': dates_of(p), 'pv': 1 if p['private'] else 0,
                   'p': p['parents'], 'c': p['children'],
                   'f': [[(F[fid]['wife'] if F[fid]['husband'] == i else F[fid]['husband']), F[fid]['children']]
                         for fid in p['fams']],
                   'bp': (p['birth'] or {}).get('place', '')}

    # media gallery index (photos in media/photos/ + image records in media/)
    img_exts = ('.jpg', '.jpeg', '.png', '.webp', '.gif')
    captions = {}
    ref_people = {}
    ref_sources = {}
    for pid_k, d_p in people.items():
        if pid_k in redact:
            continue
        for m_ent in (d_p.get('media') or []):
            m_path = m_ent.get('file') or m_ent.get('path') if isinstance(m_ent, dict) else str(m_ent)
            if not m_path:
                continue
            fn = os.path.basename(str(m_path))
            ref_people.setdefault(fn, set()).add(pid_k)
            if isinstance(m_ent, dict):
                cap = (m_ent.get('caption') or '').strip()
                if cap:
                    captions.setdefault(fn, cap)
                src = m_ent.get('source')
                if src:
                    for s_id in (src if isinstance(src, list) else [src]):
                        if s_id:
                            ref_sources.setdefault(fn, set()).add(str(s_id))
        body_txt = d_p.get('_body') or ''
        for m_img in re.finditer(r'!\[([^\]]*)\]\(([^)]+)\)', body_txt):
            fn = os.path.basename(m_img.group(2))
            if m_img.group(1).strip():
                captions.setdefault(fn, m_img.group(1).strip())
            ref_people.setdefault(fn, set()).add(pid_k)
        for m_ref in re.finditer(r'media/photos/([^\s`)\'"]+)', body_txt):
            ref_people.setdefault(os.path.basename(m_ref.group(1)), set()).add(pid_k)

    def _pretty_caption(fn):
        stem = os.path.splitext(fn)[0]
        stem = re.sub(r'^(?:[PFS]\d{4}(?:-or-[PFS]\d{4})?-)+', '', stem, flags=re.I)
        return stem.replace('-', ' ').replace('_', ' ').strip().capitalize()

    def photo_ok(fn):
        """Leave out a photo filed under a living person, or under a family with a living partner."""
        for rid in re.findall(r'(?<![A-Za-z0-9])([PF]\d{4})(?!\d)', fn, re.I):
            rid_u = rid.upper()
            if rid_u in redact or (rid_u in F and {F[rid_u]['husband'], F[rid_u]['wife']} & redact):
                return False
        return True

    media_items = []
    photos_dir = os.path.join('media', 'photos')
    if os.path.isdir(photos_dir):
        for fn in sorted(os.listdir(photos_dir)):
            if fn.startswith('.') or not fn.lower().endswith(img_exts):
                continue
            if not photo_ok(fn):
                continue
            pids = set(ref_people.get(fn, set()))
            fids = set()
            for m_id in re.finditer(r'(?<![A-Za-z0-9])([PF]\d{4})(?![0-9])', fn, re.I):
                rid = m_id.group(1).upper()
                if rid.startswith('P') and rid in people_out:
                    pids.add(rid)
                elif rid.startswith('F') and rid in F:
                    fids.add(rid)
                    for sp in (F[rid].get('husband'), F[rid].get('wife')):
                        if sp and sp in people_out:
                            pids.add(sp)
            media_items.append({
                'file': fn,
                'href': args.media_base + 'photos/' + fn,
                'kind': 'photo',
                'caption': captions.get(fn) or _pretty_caption(fn),
                'people': sorted(p_id for p_id in pids if p_id in people_out),
                'families': sorted(fids),
                'sources': sorted(s_id for s_id in ref_sources.get(fn, set()) if s_id in sources_out),
            })
    for fn in sorted(media):
        if fn.startswith('.') or not fn.lower().endswith(img_exts):
            continue
        if not os.path.isfile(os.path.join('media', fn)):
            continue
        sid = fn[:5]
        if sid not in sources_out:
            continue
        pids = [b for b in sources_out[sid]['backlinks'] if b.startswith('P') and not b.startswith('PR') and b in people_out]
        media_items.append({
            'file': fn,
            'href': args.media_base + fn,
            'kind': 'document',
            'caption': sources_out[sid]['title'],
            'people': sorted(set(pids)),
            'families': [],
            'sources': [sid],
        })

    commit = ''
    try:
        commit = subprocess.run(['git', 'log', '-1', '--format=%h %cd', '--date=format:%Y-%m-%d %H:%M'],
                                capture_output=True, text=True).stdout.strip()
    except Exception:
        pass
    queue_html, _ = md_to_html(queue['_body'], linker, sort_timeline=False)
    data = {
        'people': people_out, 'sources': sources_out, 'questions': questions_out, 'proofs': proofs_out,
        'families': families_out, 'media': media_items, 'articles': articles_out, 'queue': queue_html,
        'tree': tree, 'labels': labels, 'roots': [cfg['start_person']] if cfg['start_person'] in P else [],
        'repo': REPO_URL, 'built': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), 'commit': commit,
        'living': mode, 'example': bool(cfg['example_data']),
        'site': {'name': str(cfg['site_name']), 'tagline': str(cfg['tagline'])},
        'map_base': 'map/' if args.copy_media else '../tools/map/',
        'stats': {'people': len(people_out), 'sources': len(sources_out), 'families': len(families_out),
                  'articles': len(articles_out),
                  'media': len(media_items), 'questions': len(questions_out),
                  'open_questions': sum(1 for q in questions_out.values() if q['status'] == 'open')},
    }
    if mode == 'hide':
        left = names_left(data, P, redact)
        if left:
            raise SystemExit('Nothing was written: living people would still be named.\n  ' + '\n  '.join(left[:40])
                             + '\nReword those places, mark the person living: false if they have died, or see docs/PRIVACY.md.')
    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site_template.html'), encoding='utf-8').read().replace('__SITE_NAME__', html.escape(data['site']['name']))
    os.makedirs(args.out, exist_ok=True)
    out = write_page(tpl, data, args.out, split=args.copy_media, site_url=args.site_url or cfg.get('site_url', ''))
    if args.copy_media:
        import shutil
        here = os.path.dirname(os.path.abspath(__file__))
        shutil.copytree(os.path.join(here, 'map'), os.path.join(args.out, 'map'), dirs_exist_ok=True)
        md = os.path.join(args.out, 'media')
        os.makedirs(md, exist_ok=True)
        n = 0
        for m in media:
            src_p = os.path.join('media', m)
            if os.path.isfile(src_p) and m[:5] in sources_out:
                shutil.copy2(src_p, os.path.join(md, m))
                n += 1
        photos_src = os.path.join('media', 'photos')
        if os.path.isdir(photos_src):
            photos_dst = os.path.join(md, 'photos')
            os.makedirs(photos_dst, exist_ok=True)
            for fn in sorted(os.listdir(photos_src)):
                if fn.startswith('.'):
                    continue
                fp = os.path.join(photos_src, fn)
                if not os.path.isfile(fp):
                    continue
                if not photo_ok(fn):
                    continue
                shutil.copy2(fp, os.path.join(photos_dst, fn))
                n += 1
        print(f'copied {n} media files to {md}')
    print(f'wrote {out}: {len(people_out)} people, {len(sources_out)} sources, {len(families_out)} families'
          + (f'; {len(redact)} living or possibly living people left out' if redact else f'; living people: {mode}'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--root', default='.', help='repository root (default: current directory)')
    ap.add_argument('--website', action='store_true', help='build dist/, the folder to put online, with its media and map files')
    ap.add_argument('--living', choices=archive.LIVING_MODES, help='how to treat living people (default: archive.yaml for --website, else full)')
    ap.add_argument('--out', help='output folder (default: site, or dist with --website)')
    ap.add_argument('--no-stubs', action='store_true', help="don't create entries for people named only in a family's children list")
    ap.add_argument('--site-url', default='', help='canonical public site origin for Open Graph URLs')
    build(ap.parse_args())
