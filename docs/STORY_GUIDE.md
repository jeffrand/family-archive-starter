# How to write a life story

Each person's page in `people/` is a short life story that anyone in the family can enjoy. It tells what
happened to the person. It does not tell how we found out. The people in the examples below are invented.

**If this is your archive,** ask your agent: *"Write my great-grandmother's story."* This guide is for the agent. For longer
pieces about a whole line, a move or a place, use [the family story guide](../articles/STYLE.md) as well.

## Before you write

1. Gather everything the archive has on the person: birth, marriage, death, censuses, wills, letters, photos.
2. Put it in order of time, and work out ages. "Widowed at 34 with six children" says more than two dates.
3. Look for the thing that made this life different: a trade, a journey, a war, a quarrel, a failed shop.
4. Read the sources themselves. Do not write from an old note alone.

## The shape of a page

- **Title:** the name, with a woman's birth surname. `# Anna Berg`. The site adds the dates and the timeline.
- **Opening:** one or two sentences on who they were and what stands out.
- **`## Biography`:** birth and parents, then childhood, work, marriage, children, moves, wars, losses, in order of time.
  End with death, age, and burial.
- **`## What is uncertain`:** only if there is real doubt. Leave it out otherwise.

Let the length follow the evidence. One record makes two or three sentences. Never pad.

## Writing it

- Use plain words and full, short sentences. Explain old trades and terms: "a cooper, who made barrels".
- Give facts, not praise. "She ran the farm alone for 20 years" beats "she was a strong woman".
- Tie the person to the world around them when it touched them: a war, a mine, a new railroad. Keep it to a sentence.
- Do not invent feelings, reasons or scenes. If you are drawing a conclusion, say "probably" or "may have".
- Leave out record numbers, film numbers, tree ids and abbreviations. Those belong in the source.
- Tell hard things plainly: slavery, debt, desertion, children who died.
- Tell a family legend as a legend: "The family said that ...".

## Sources and links

- End each fact, or group of facts from one record, with its source number: `[S0123]`. Every number must exist.
- Cite the source that really says it. If a sentence has no source, find one or take the sentence out.
- Link a relative the first time they appear, by their number: `[Peter Lund](P0002)`. Link places and events to a good article about them.
- Save a portrait as `media/photos/P0001-anna-berg-portrait.jpg`, and the site adds it to the page.

## What to leave out

- How, when or where something was searched, found or added.
- Links that were removed, and earlier conclusions that proved wrong. Just give the right fact.
- To-do lists and next steps. Keep those in the research log or queue.

## Doubt

Keep "probably" in the story wherever the evidence is not certain. Under `## What is uncertain`, say in one or
two sentences what the records disagree about, with both sources. Do not describe the search.

## Example

Before:

> Anna Lund (P0001). b. 1841. Found in 1880 census 3 May, added from an online tree. Possibly m. twice, disproved.
> Next steps: check probate.

After:

> # Anna Berg
>
> Anna Berg was a midwife in Millbrook who raised six children alone [S0003, S0005].
>
> ## Biography
>
> She was born on a farm near Millbrook on 2 March 1841, the third child of Nils Berg and Karin Holm [S0001].
> At 19 she married [Peter Lund](P0002), a cooper, who made barrels for the town's mill [S0002].
>
> Peter died in 1875 and left her, at 34, with six children [S0003]. She became a midwife. In 1880 her two
> eldest sons worked at the mill, and the younger children were in school [S0004]. Her obituary said that she had
> delivered half the town [S0005]. She died on 9 November 1919, aged 78 [S0005].
>
> ## What is uncertain
>
> - Her birthplace. Her marriage record says Millbrook [S0002], but the 1880 census says Ashford [S0004].

## Last check

1. Read it aloud. Would a cousin who knows nothing about genealogy follow it and want to finish it?
2. Compare every date, age, name and place with the source cited beside it.
3. Check that ages add up and that events are in order.
4. Run `python3 tools/update.py`, which must show 0 errors, and open the page to see that links and pictures work.
