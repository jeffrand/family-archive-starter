# Family stories: style guide

These stories are written for the whole family. They should
read like a good magazine feature or a well-written Wikipedia article: clear, warm, specific, and
honest about what is and isn't known. Every statement can be traced to a record in this archive.

## The one rule

**Nothing is invented.** No made-up dialogue, thoughts, feelings, weather, scenery, or "she must
have felt". If a record doesn't say it, the story doesn't say it. Context from outside the archive
(what a cloth dresser did, how long the crossing took in 1912) is fine when it is general,
well known, and clearly separate from what the records say about our people; link it to a
reference (Wikipedia is fine) rather than to an archive source.

## Citations

- Put the source id in square brackets after the sentence or clause it supports: `[S0003]`, or
  several at once `[S0003, S0004]`. The site turns these into numbered footnotes.
- Every prose paragraph cites at least one source. `python3 tools/articles.py check` flags any
  paragraph that doesn't.
- Link people the first time they appear in a section: `[Henry Alder](P0008)`. Link other
  stories the same way: `[two young men](A0001)`.
- Cite the best source for a fact (an original record beats a compiled genealogy, which beats a
  family tree). Use `python3 tools/articles.py dossier` to see every assertion and its sources.

## Saying how sure we are

Match the words to the confidence of the assertion you are using:

| Confidence in the archive | How to write it |
| --- | --- |
| proven | state it plainly: "He landed at New York in April 1912." |
| probable | "probably", "very likely", "records point to" |
| candidate | "may have", "one possibility is" |
| conflict | lay out both versions and the sources for each |
| family knowledge | say it is a family story: "Family memory says...", "Nora recalls..." |

Family knowledge sources are cited like any other, and the site marks
them in purple. The checker flags a paragraph that cites only family knowledge without words
like "family story", "remembers", or "according to the family".

## Voice and shape

- Lead with the most interesting true thing, not with "Henry Alder was born in...".
- Write in past tense, third person. Use plain words. Explain old terms once (cordwainer,
  freeman, cloth dresser).
- Prefer the specific detail from the record (the ship's name, the street address, the $30 in
  his pocket) over generalities.
- Be open about what isn't known, in one plain sentence: "Her parents are not known." Tell the family's
  history, not the research: no searches, dates of our work, removed links, earlier versions, disproved
  claims or to-do lists (METHODOLOGY.md, "The person's story, not the research").
- Living people: keep the focus on ancestors. When the website hides living people, any paragraph that
  names one is dropped, and a story that names one in its title or summary is left out entirely.
- Dates: "8 April 1627"; years alone when the day isn't known. Old-style dates as recorded
  ("26 January 1649/50") with a plain-English note the first time.
- Places: as the record gives them, with the modern name in parentheses when it helps.

## Lengths (defaults)

| Kind | Typical length |
| --- | --- |
| Line history | 1,500-3,000 words, one section per generation or era |
| Migration story, A life in records, Ancestors in history, Place piece | 600-1,500 words |
| Mystery and brick wall | 500-1,200 words, ending with what is known today |
| Did you know? | 60-200 words each; several can share one file |

## Kinds of story

1. **Line history** (`line-history`): one surname line from the earliest known ancestor to the
   present, generation by generation.
2. **Migration story** (`migration`): one family's move, with ships, dates and destinations.
3. **A life in records** (`life-in-records`): one person told through their documents.
4. **Ancestors in history** (`in-history`): what the family was doing during big events.
5. **Place piece** (`place`): a town or parish the family lived in for generations.
6. **Mystery and brick wall** (`mystery`): an open question in the family's history, with
   what is known and where the records disagree.
7. **Did you know?** (`did-you-know`): short surprising finds, good for kids and for sharing.

## Workflow

1. `python3 tools/articles.py dossier --surname Alder --from P0001 --verbose > /tmp/alder.txt`
   (or `--people P0008,P0009`) to get every fact and source for the people involved.
2. Copy `articles/TEMPLATE.md` to `articles/A####-slug.md` (next free number) and write.
3. `python3 tools/articles.py check` until it shows 0 errors and no review items for your story.
4. `python3 tools/articles.py stamp A####` to record which sources the story was checked against.
5. `python3 tools/articles.py status` rewrites `articles/STATUS.md`.
6. Run `python3 tools/update.py` and commit.

## Keeping stories current

When a new source is added or an existing one edited, any story whose `people:` it touches is
listed as **needs update** by `articles.py check` and in `articles/STATUS.md`. The website does not
show this, because it is about the work and not the family. **Update the story in the same batch:** re-read every new or edited source flagged for the article, revise
the story's prose and citations to state the facts as now known (without mentioning what the story used to say), run `python3 tools/articles.py check` (0 errors), `python3 tools/articles.py stamp A####`,
and `python3 tools/articles.py status` before committing. If source ids are renumbered,
`python3 tools/articles.py remap <map.yaml>` rewrites the citations.
