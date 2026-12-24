# Working with an AI assistant

This archive was designed to be kept by a person and an AI assistant together. The assistant is good at the patient parts: transcribing, citing, checking, and noticing that two records can't be the same man. You bring what the family knows, access to the record sites, and the last word.

You don't need one. Everything here works by hand.

## Starting from what you know

First, [open accounts at Ancestry (paid), FamilySearch and WikiTree](../README.md#to-do-first-open-three-accounts), and sign in to them in your browser.

The easiest way to begin is to point your agent at the starter repository and tell it, briefly, what you know about your family. Copy this and put in your own details:

> Set up a family archive for me from https://github.com/jeffrand/family-archive-starter. Read its AGENTS.md first, and keep my copy private.
>
> Here is what I know. I'm Jane Doe, born 4 May 1980 in Dayton, Ohio. My father, John Doe, was born in 1952 in Toledo. My mother, Mary Roe, was born about 1955 in Cork, Ireland, and died in 2019. Dad's father was Walter Doe, a railway man, born around 1920, maybe in Pennsylvania. Mom's parents came over from Cork in the 1950s. I don't know their first names.

**Dates of birth and the places where people were born help most.** They are what tells your grandfather apart from everyone else with his name. After those, give full names, women's surnames before marriage, and dates and places of marriage and death. Go back as far as you can, and don't worry about gaps: "about 1920" and "maybe Pennsylvania" are useful. Say which parts you are unsure of.

What you type goes to the company that runs the assistant, so leave out anything about living relatives that you wouldn't want to share with it. A birth year is enough to begin with.

The steps the agent follows are in [AGENTS.md](../AGENTS.md#setting-up-an-archive-for-someone-new). When it finishes, check the people and parent links it made against what you told it.

## Working in your archive

Any assistant that can read and edit files in a repository will do. With [Claude Code](https://claude.com/product/claude-code), open your copy of the repository and start. It reads `CLAUDE.md` by itself, which sends it to `BRIEF.md` for the rules. For another assistant, begin with: *"Read BRIEF.md and data/SCHEMA.md before you do anything."*

## Things to ask for

**Being interviewed, if you'd rather answer questions**
> Read BRIEF.md. Then interview me about my parents and grandparents, one question at a time. Write what I tell you as a family-knowledge source, create the people and families, run tools/update.py, and show me what you made.

**Adding a record**
> Here is a photo of my grandfather's death certificate. Transcribe it exactly, create one source file for it with every fact it gives, and tell me anything you could not read. Then run the checks.

**Taking on a question**
> Work on Q0001. Plan the search first: which records would settle it, and which can be searched for free. Log every page you open, including those with nothing. Stop and show me before you attach any new parents.

**Testing a weak link**
> Argue against the conclusion in PR0001. Look for a second person of the same name and age who fits as well.

**Writing**
> Write a migration story about the Doe family following articles/STYLE.md. Every paragraph needs a source.

**Deploying**
> Follow docs/DEPLOYMENT.md, option B. Before anything goes online, build with the hide setting and confirm that no living person appears. Tell me when I need to click something.

## Working rules

These are in `BRIEF.md`, and they matter most when an assistant is moving fast.

- **Small batches.** A few records, then check, commit and look. A mistake in a parent link multiplies through every generation above it.
- **One record, one source.** Assistants like to write "batch" files that sum up a session. Then nobody can tell which record said what.
- **Never invent.** If a detail can't be traced to a record, it doesn't go in. Open a few footnotes in each batch yourself and compare them with the record.
- **Online trees are clues**, however many of them agree. They copy each other.
- **Keep the decisions.** Write what you asked for and decided in `PROMPTS.md`, so that the next session, or the next person, knows why things are as they are.

## Record sites and sign-ins

Sign in to Ancestry, FamilySearch or a newspaper site yourself, in your own browser. Never type a password into a chat or a file. Some sites restrict automated use, so read their terms, and let the assistant work at a person's pace. When a site shows a check to prove you are human, that is yours to do.

Letters to archives go out in your name. Have the assistant draft them in `correspondence/`, and read each one before it is sent.

## Reading old records with an assistant

- Ask for the transcription **first** and the interpretation second.
- Have uncertain words marked, `[Trevenna?]`, and not smoothed over.
- When a name matches nothing, look at the image again at a larger size before trying new theories. A misread letter is the likeliest reason.
