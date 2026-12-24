# Methodology

How facts get into this archive, how sure it is of them, and how it reaches the web. The aim is that a stranger could follow these steps and arrive at the same conclusions.

1. [The standard](#the-standard)
2. [The process](#the-process)
3. [One record, one source](#one-record-one-source)
4. [How sure are we?](#how-sure-are-we)
5. [When records disagree](#when-records-disagree)
6. [Family knowledge](#family-knowledge)
7. [Searches that found nothing](#searches-that-found-nothing)
8. [Online trees and printed genealogies](#online-trees-and-printed-genealogies)
9. [The person's story, not the research](#the-persons-story-not-the-research)
10. [How much detail](#how-much-detail)
11. [Living people](#living-people)
12. [Keeping stories true](#keeping-stories-true)
13. [From the archive to the web](#from-the-archive-to-the-web)
14. [Changing these rules](#changing-these-rules)

## The standard

The archive follows the Genealogical Proof Standard of the [Board for Certification of Genealogists](https://bcgcertification.org/). A conclusion is proven when there has been:

1. a reasonably exhaustive search,
2. a complete citation for every statement,
3. analysis and comparison of the evidence,
4. an answer to any evidence that conflicts, and
5. a written conclusion.

Each source is graded three ways:

| Question | Values |
| --- | --- |
| What kind of source is it? | **original** (the first recording), **derivative** (a copy, index or abstract), **authored** (a book, obituary or tree) |
| Did the informant know? | **primary** (they were there), **secondary** (they were told), **undetermined** |
| How does it answer the question? | **direct** (says so), **indirect** (only together with others), **negative** (something is missing that should be there) |

One record can be both. A death certificate is primary for the death and secondary for the birth eighty years earlier.

## The process

1. **Start from yourself** and work back one generation at a time. Never skip one to reach an interesting ancestor.
2. **Write down what the family knows** as a source of its own.
3. **Take one question at a time,** the nearest unproven link first. Give it a file in `questions/`.
4. **Decide which records would settle it** before you search.
5. **Log every search,** including those that found nothing.
6. **Turn each useful record into a source** with its citation, link, image and assertions.
7. **Conclude.** An easy conclusion rests on its citations. A hard one gets a written argument in `proofs/`.
8. **Check, rebuild and commit** (`python3 tools/update.py`), then update `RESEARCH_QUEUE.md`.

Work in small batches and commit often. A wrong parent is easy to remove the same day and hard to remove once forty ancestors stand on them.

## One record, one source

A source is exactly one document: one certificate, one census household, one headstone, one will, one book, one conversation. Every link in its file is a view of that same record.

A file that sums up a session ("Doe family, 14 records") looks efficient, but a reader who clicks a footnote then faces fourteen records and no way to tell which one says it.

Every fact the record gives is an **assertion** in that source's file: who, what, when, where, the record's own words, and how sure. The timelines, infoboxes and maps are worked out from assertions, so a fact is written once and can't drift out of step with its copies. The format is in [data/SCHEMA.md](data/SCHEMA.md).

**Citations.** Write enough for a stranger to find the same record with the link broken: who made it, what it is, the volume and page or certificate number, the name and date. The link goes to the record's own page, not to a search.

**Images.** Save a copy of each record image where you are allowed to, named by source number. Websites close and subscriptions end. Respect copyright: for a recent obituary, save the facts and the link, not the full text.

## How sure are we?

| Confidence | Use it when | In prose |
| --- | --- | --- |
| `proven` | The proof standard is met. For an everyday fact, an original record that is clearly about this person | State it plainly |
| `probable` | The evidence points this way and nothing contradicts it, but a gap remains | "probably" |
| `candidate` | It fits, and so might someone else | "may have been" |
| `family-knowledge` | A relative remembers it and no record has been found | "The family remembers..." |
| `conflict` | A record says it, and better evidence says otherwise | Explain, or leave it off the timeline |

A **parent link** needs more than a matching name. Before you add one, ask: could a second person of that name and age live there? What ties this child to this couple, other than the name? If the honest answer is "nothing yet", it is a candidate, and it belongs in `questions/`.

A chain is only as strong as its weakest link. If one generation is probable, everything above it is at best probable as a descent, however well documented those ancestors are.

## When records disagree

1. Keep both. Each assertion records what its own document says.
2. Make sure they are about the same person.
3. Weigh them: who gave the information, how long after the event, and why they might be wrong or untruthful.
4. Write the decision in the person's file as a `birth:`, `death:` or `burial:` conclusion with its sources. If it took an argument, write a proof and name it there.
5. Mark the losing claim `conflict`, with `timeline: false` if it would confuse a reader.

Check the unstated assumption too. "Nobody lives to 104" is not evidence, and some people do.

## Family knowledge

What relatives remember is evidence, and often the only evidence for what people were like. Record each conversation as a source: who, when, and in their own words where you can.

- Keep a memory as the person put it. "She thought they came from near Halifax" shouldn't become "from Halifax".
- When a record contradicts it, don't delete it. What the family believed is part of the history. Note on the source what the record showed.
- Ask living relatives early. One sentence from an aunt can settle what weeks of searching can't.

## Searches that found nothing

A record you find leaves a source behind. A search that finds nothing leaves no trace unless you write it down, and then someone repeats it.

Every page or collection opened gets a row in `log/pages-visited.csv`:

| Outcome | Meaning |
| --- | --- |
| `FOUND` | Evidence was taken and cited |
| `NOT FOUND` | Searched properly, and it wasn't there |
| `INCONCLUSIVE` | Candidates, none that can be accepted or ruled out |
| `BLOCKED` | Couldn't be read: sign-in, bot check, site down |
| `REJECTED` | A tempting match that turned out to be someone else |
| `RETRACTED` | A conclusion drawn here and later withdrawn |
| `CORRECTED` | A reading revised after a second look |

"Not found" and "couldn't look" need different next steps, which is why they are kept apart. And an empty result means something only if the index covers that place and those years.

`log/research-log.csv` records the searches themselves, with the terms used. `PAGES.md` is a readable view, made by the tools.

## Online trees and printed genealogies

- Trees on Ancestry, FamilySearch, WikiTree and elsewhere are for **clues**. Follow their citations and cite the record. Many trees agreeing usually means they copied one another.
- A claim known only from a tree is `candidate`, or `probable` if the tree shows its reasoning and the reasoning is sound. It is never `proven`.
- Printed family histories from before about 1950 often join an emigrant to a noble family on hope alone. Look for a later article that tested the claim. Stop at the last sound generation, and note the rejected line on the source.
- If you haven't read an article yourself, cite the page where you saw it summarised and say so.

## The person's story, not the research

A person's page and a family story say what is known about their life, and how sure it is. They don't say how you came to know it.

**Leave off the page:** how or when something was searched or added; links that were removed; earlier conclusions that proved wrong; to-do lists.

**Keep:** every citation; "probably" and "may have"; doubt that is still alive, in plain words under `## What is uncertain`; and family legends, told as legends.

When a conclusion turns out to be wrong, rewrite the page as though it had never been there. The history of the research belongs in `questions/`, `log/`, `RESEARCH_QUEUE.md` and the source's own page. The checker reports an error when a page uses the usual research phrases.

## How much detail

The goal is an encyclopedia-style article for each close ancestor. For the first five or six generations, look for:

- exact dates of birth, marriage and death, and the burial place (`burial:`), since who is buried beside whom is evidence too
- every child, checked against each census, will and obituary
- schooling, trades and employers, homes and moves
- religion and the congregation, and military service
- a portrait

Children who are known only by name go in the family's `children_unlinked:` until someone researches them. More distant generations can be brief.

## Living people

- Each person's file says `living: true`, `false` or `unknown`. Unknown is treated as living unless the dates rule it out.
- The repository holds the full record and stays private. The website applies the setting in `archive.yaml`, and leaves living people out unless you decide otherwise.
- Never recorded: ID numbers, account numbers, passwords, medical records.
- Tell relatives what you keep, and take people out if they ask.

Details, and the limits of the automatic hiding, are in [docs/PRIVACY.md](docs/PRIVACY.md).

## Keeping stories true

A family story in `articles/` lists the people it is about. When a source about any of them is added or edited, the checker marks the story as needing an update. Fix it in the same batch: reread the changed sources, correct the prose and citations, then stamp it (`python3 tools/articles.py stamp A####`). [articles/STYLE.md](articles/STYLE.md) covers voice and citation.

## From the archive to the web

The agent carries out every stage. The owner reads the result and decides who can see it.

Publishing is part of the method. The site is always built from the records and never edited by hand, so what relatives read is what the archive can support.

| Stage | What happens | Command or place |
| --- | --- | --- |
| 1. Check | Every record is validated. Errors must be 0 | `python3 tools/check_archive.py` |
| 2. Rebuild | Generated lists and your own copy of the site are refreshed | `python3 tools/update.py` |
| 3. Read | Read the changed pages in `site/index.html`, and show them to the owner | a browser |
| 4. Commit | One commit per finding or small batch, saying what was added | `git commit`, `git push` |
| 5. Verify | GitHub repeats the checks, tests the tools and tries the build | `.github/workflows/check.yml` |
| 6. Publish | The host builds `dist/`, applies the living-people setting and puts it online | `sh tools/build_public.sh`, `wrangler.jsonc` |
| 7. Confirm | Open the live site signed out, and check the build date and that no living person shows | a private browser window |

Principles behind it:

- **`main` is what is published.** Unfinished work stays on a branch.
- **Built files are not committed.** They can always be made again, and they would swell the history.
- **The safe setting is the default.** Showing living people is a deliberate change, made after a login is in place and tested.
- **Going back is easy.** Revert the commit, and the site follows.

The full steps for the agent, from no site to one behind a login, are in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Changing these rules

These rules are a starting point. When you change one, edit this file in the same commit, and note the decision in `PROMPTS.md`.
