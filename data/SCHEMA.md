# Data format

Every fact lives in `data/`, in small [YAML](https://learnxinyminutes.com/docs/yaml/) files that you can open in any text editor. The Markdown files in `people/`, `families/` and `sources/` hold **writing only**. Timelines on the site are made from the data, so never type one into a Markdown file.

The model follows [GEDCOM 7](https://gedcom.io/) and [Gramps](https://gramps-project.org/) (people, families, sources, events with citations), with one idea added: record what each document says, in its own words, before you decide what is true.

## The files

| File | Holds |
| --- | --- |
| `data/people/P####.yaml` | Who the person is: names, sex, living or not. Optional conclusions about birth, death and burial |
| `data/families/F####.yaml` | Husband, wife, children, marriage |
| `data/sources/S####.yaml` | Exactly one record: citation, link, and its `assertions:` |
| `people/P####-slug.md` | The person's story |
| `families/F####.md` | Optional notes |
| `sources/S####-slug.md` | Optional transcription and assessment |

Every id is a letter and four digits, matches its file name, and is never reused: `P` person, `F` family, `S` source, `Q` question, `PR` proof, `A` article. `python3 tools/next_id.py` prints the next free ones.

## A person

```yaml
id: P0008
created: '2026-01-15T12:00:00Z'    # drives the "Recent changes" page
updated: '2026-01-15T12:00:00Z'    # change it when the facts change
given: Henry
surname: Alder                     # surname at birth; use unknown if you don't know it
sex: M                             # M, F or U
living: false                      # true, false or unknown
```

Optional:

| Field | Example |
| --- | --- |
| `married_surname`, `also_known_as`, `title`, `suffix` | `Alder`, `Harry`, `Rev.`, `Jr.` |
| `alt_surnames` | `[Allder, Elder]` |
| `occupation`, `education`, `religion`, `church`, `military` | One line each, shown in the box at the top of the page. Markdown links work |
| `birth`, `death` | A conclusion, see below |
| `burial` | `{cemetery: ..., place: ..., note: 'Section 4', sources: [S0010]}` |

**Birth and death conclusions.** Usually leave these out: the site picks the best assertion, where proven beats probable and a full date beats a year. Write one only when records disagree and you have decided. Cite the sources, and the proof if there is one:

```yaml
birth: {date: '1894-03-14', place: 'Leeds, Yorkshire, England', confidence: proven,
        sources: [S0002, S0015], proof: PR0001, note: 'His 1927 citizenship papers say 1895.'}
```

## A family

```yaml
id: F0004
husband: P0008
wife: P0009
children: [P0004]                         # in birth order. The only place parent links are stored
children_unlinked: ['Rose (b. 1923)']     # named children with no file of their own yet
marriage: {date: '1921-05-07', place: 'Cleveland, Cuyahoga County, Ohio', sources: [S0005]}
sources: [S0005, S0007, S0008]            # what shows that this family existed
```

- Leave `husband` or `wife` out when the partner isn't known, and explain in `husband_note` or `wife_note`.
- Someone who married twice is in two families.
- For a same-sex couple, put either partner in either field. The site calls them partners. The checker lists the family for review; leave it.
- The site doesn't distinguish adopted children. Say so in the family's notes.

## A source and its assertions

One record per file. Copy `templates/source.yaml` to start.

```yaml
id: S0005
created: '2026-01-15T12:00:00Z'
updated: '2026-01-15T12:00:00Z'
title: Ohio marriage record, Henry Alder and Margaret Doyle, 1921
type: original (register image)
information: primary (marriage); secondary (birthplaces)
evidence: direct
repository: Cuyahoga County
citation: 'Cuyahoga County, Ohio, marriage records, vol. 118, p. 203, Alder-Doyle, 7 May 1921'
url: https://example.org/records/marriage-1921-alder-doyle
assertions:
  - id: S0005-A01                  # source id, -A, and a number. Never reused
    persons: [P0008, P0009]
    type: marriage
    date: '1921-05-07'
    place: Cleveland, Cuyahoga County, Ohio
    value: Henry Alder and Margaret Doyle married          # what a reader sees on the timeline
    as_recorded: 'Henry Alder, 27, toolmaker, b. Leeds'    # what the record says, as written
    confidence: proven
```

Optional source fields:

| Field | Meaning |
| --- | --- |
| `record_urls`, `image_urls`, `findagrave` | Other views of the **same** record |
| `accessed`, `found_via`, `provided_by`, `pages`, `note` | How and where it was seen |
| `transcription` | The full text. Long ones can go in `sources/S####-slug.md` |
| `media_status` | Why no image is saved, such as `reading room only` |
| `link_status: open` with `open_reason` | A claim with no record behind it yet, and what would settle it |

For something a relative told you, use `type: family knowledge`. The site marks those footnotes in purple. Avoid the words "family" and "tradition" in the `type` or `title` of an ordinary record, because they mark it as family knowledge too.

### Assertion fields

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | `S####-A##`, unique; next free number in that file |
| `persons` | yes* | person ids the fact is about. *Or `unidentified: "Rose Alder, 17"` |
| `type` | yes | one of the types below |
| `date` | if known | ISO where possible: `1958-09-02`, `1958-09`, `1958`; or `abt 1874`, `before 1900`, `1940-1950`. Write years before 1000 with four digits, such as `0899-10-26` or `abt 0849`, so that sorting works |
| `value` | yes | the timeline line, written for a reader (markdown links allowed) |
| `place` | if known | as specific as the record allows |
| `as_recorded` | recommended | names, ages and spellings exactly as the record has them |
| `confidence` | yes | `proven`, `probable`, `candidate`, `family-knowledge` or `conflict` |
| `confidence_note` | no | how the record was judged, e.g. `index only`, `date proven; village probable`. Shown on the source's page, not on the person's |
| `sources` | no | further sources for the same fact (the file's own source is implied) |
| `note` | no | reasoning, doubts |
| `timeline: false` | no | keep it off the person's timeline (e.g. a household member's age, or a claim that proved wrong) |

Types: `birth baptism death burial marriage divorce census residence immigration emigration
naturalization military education occupation religion property court obituary family travel event`.
Use `family` for an event in a relative's life that belongs on this person's timeline (a child
born, widowed). Use `event` when nothing else fits.

**Several people, one fact:** a census household or a marriage is one assertion with several
`persons:` when the same text reads well on each timeline; otherwise one assertion per person.

**Without a source:** a fact whose source is lost can sit in the person's own file under `assertions:`, with ids like `P0008-A01`. The checker lists these for review. It is better to create a source.

## Dates and places

- Dates: `1958-09-02`, `1958-09`, `1958`, `abt 1874`, `before 1900`, `after 1900`, `1940-1950`. Put quotes around full dates. Write years before 1000 with four digits (`0899`), so they sort properly.
- Places: small to large, `Camborne, Cornwall, England`. Use the name at the time and add today's in parentheses if it helps. [The map](../docs/MAP.md) reads these.

## Images

| Put it in | Name it | It appears on |
| --- | --- | --- |
| `media/` | `S0010-headstone.jpg` | The source's page, and the people it names |
| `media/photos/` | `P0008-henry-alder-portrait.jpg` | The person's page. "portrait" in the name makes it the main picture |
| `media/photos/` | `F0004-wedding.jpg` | Both partners' pages |

## Checking

`python3 tools/check_archive.py` tests all of this. `tools/archive.py` is the only code that reads these files, so a change to the format starts there.
