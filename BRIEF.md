# Brief for the agent

The short version of the rules. The reasons are in [METHODOLOGY.md](METHODOLOGY.md).

## The job

Build a documented family history in which every conclusion cites a source. Begin with `archive.yaml` (whose archive it is), `RESEARCH_QUEUE.md` (what is next) and `PROMPTS.md` (what the owner has decided). Update from `main` before you start.

## Where things go

| Path | What goes in it |
| --- | --- |
| `data/people/P####.yaml` | Who a person is: names, sex, living or not. Birth, death and burial conclusions only when needed |
| `data/families/F####.yaml` | Husband, wife, children, marriage. **The only place family links live** |
| `data/sources/S####.yaml` | One record: citation, link, and its `assertions:`, which hold every fact it gives |
| `people/P####-slug.md` | The person's story: see [docs/STORY_GUIDE.md](docs/STORY_GUIDE.md). No timeline table, no `---` block at the top |
| `sources/S####-slug.md` | Optional: a long transcription, or how far to trust the record |
| `questions/Q####-slug.md` | An open problem: what was tried, what would settle it |
| `proofs/PR####-slug.md` | A written argument, where a conclusion needed one |
| `articles/A####-slug.md` | A family story. See [articles/STYLE.md](articles/STYLE.md) |
| `media/S####-name.jpg`, `media/photos/P####-name.jpg` | Record images; portraits and photos |
| `log/pages-visited.csv` | Every page opened, **including those that held nothing** |
| `log/research-log.csv` | Every search run, with its terms |

Numbers: `python3 tools/next_id.py`. Never reuse one.

## The rules that matter most

1. **One record, one source.** One certificate, one census household, one grave, one interview. Never a "batch" file. Reading thirty records makes thirty files.
2. **Every fact is an assertion in the source that proves it.** Write it once. Put the record's own words in `as_recorded`.
3. **Match names to records with care.** Same name and roughly the right age is a candidate, not a match. Look for a second tie: a spouse, a street, a trade, a witness.
4. **Online trees are clues.** Follow them to the record, and cite the record.
5. **Say how sure you are:** `family-knowledge`, `candidate`, `probable`, `proven` or `conflict`.
6. **A person's page tells their story, never the research.** No "not yet found", no "earlier version said". See METHODOLOGY.md.
7. **When two records disagree,** keep both, record a conclusion on the person, and write a proof if it took an argument.
8. **Log the searches that found nothing.** Otherwise someone will repeat them.
9. **Never store** ID numbers, account numbers, passwords or medical records of living people.
10. **Ask before you send, buy or publish anything.**

## After every batch

```sh
python3 tools/update.py
git add -A && git commit -m "What was added" && git pull --rebase && git push
```

`git pull --rebase` comes after the commit, or it fails on unsaved changes.

If the checker lists a story as needing an update, fix the story in the same batch: reread the changed sources, correct the prose, then `python3 tools/articles.py stamp A####`.

Describe the work under **Added**, **Changed** and **Removed**, naming each person (`P0012 Mary Roe: birth certificate added`).

## Searching well

- Ask a living relative first.
- Search part of a surname, with wildcards where the site allows them. Clerks spelled by ear.
- Read the image, not only the index. If a name matches nothing, enlarge the image and read it again before building a theory.
- Work through each census in turn. The gaps tell you where to look for a death or a move.
- Check whether an index even covers the place and years before you treat "no result" as evidence.
- Read web pages as text where you can. Use screenshots for things that really are pictures.
