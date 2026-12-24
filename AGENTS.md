# Instructions for AI agents

The working rules are in [CLAUDE.md](CLAUDE.md), [BRIEF.md](BRIEF.md) and [data/SCHEMA.md](data/SCHEMA.md). They apply to every agent. Read them before you change anything.

**The owner talks; you do the work.** They may never have used a command line. Run the commands, edit the files, commit and push yourself, and open the built site for them where you can. Don't hand them commands to run or files to edit. When only they can do something (sign in, pay, approve access, make a decision), tell them exactly what to click, one step at a time, and carry on when they have done it. Talk about people and records, not file numbers and Git.

## Setting up an archive for someone new

Use this when someone points you at the starter and tells you about their family.

Begin by asking whether they have a paid Ancestry membership and free accounts at FamilySearch and WikiTree. If any is missing, point them to [the to-do list in the README](README.md#to-do-first-open-three-accounts). They sign up, pay and sign in themselves; never ask for a password. Don't wait for the accounts: every step below works without them.

1. **Make a private copy first.** Never put family details in the public starter, or in a fork of it, because forks of a public repository are public. If you are already in the person's own private copy, go to step 2. Otherwise clone the starter and cut its link to the original:

   ```sh
   git clone https://github.com/jeffrand/family-archive-starter family-archive
   cd family-archive
   git remote remove origin
   ```

   The private repository on GitHub is their backup and what the website is published from. Make it for them, for example with `gh repo create family-archive --private --source . --remote origin`. If they have no GitHub account, or you aren't allowed to create repositories, set the archive up locally first, then walk them through that one step. Before every first push, confirm that the repository is private.

2. **Install and put the example aside.** Person `P0001` is the person whose ancestors are being traced, usually the one talking to you.

   ```sh
   python3 -m pip install -r requirements.txt
   python3 tools/start_fresh.py Jane Doe F --living --site-name "The Doe Family" --tagline "Doe · Roe"
   ```

   Use `U` if they haven't said male or female. If they have a repository, put its address in `repo_url` in `archive.yaml`.

3. **Save their account as a source.** Write what they told you, in their words, as one source with `type: family knowledge`, in `data/sources/S0001.yaml` ([example below](#example-what-the-owner-told-you)). If they passed on accounts from several relatives, make one source for each.

4. **Create the people and families** with `tools/newperson.py`, which takes the next free number and creates a family the first time you name it:

   ```sh
   python3 tools/newperson.py new john-doe John Doe M --living --spouse-in F0001
   python3 tools/newperson.py new mary-roe Mary Roe F --deceased --spouse-in F0001
   ```

   Then link the children in the family's file, `data/families/F0001.yaml`, with `children: [P0001]`. That is the only place family links live. Record women under their birth surname, with the married one in `married_surname:`. Each date and place they gave is an entry under `assertions:` in the source. Keep "about" and "maybe" as they said them. Pass `--living` or `--deceased` only when they told you or it is certain; otherwise leave both out, and the person stays off the website until their dates show they can't be living.

5. **Never fill a gap with a guess.** Don't create a person whose name isn't known. Write the gap as a question in `questions/` or in `RESEARCH_QUEUE.md`.

6. **Check and commit.** Run `python3 tools/update.py`, fix any errors, and commit. Push only to their private repository.

7. **Report back briefly.** Show the family as you recorded it, so they can correct it, and open `site/index.html` for them. Then ask for the few missing facts that would help most, starting with birth dates and birthplaces, and suggest the first three records to look for.

Don't deploy the website, contact anyone, or start searching record sites until they ask.

### Example: what the owner told you

```yaml
id: S0001
created: '2026-02-01T10:00:00Z'
updated: '2026-02-01T10:00:00Z'
title: Account by Jane Doe, 1 February 2026
type: family knowledge
information: secondary (told from memory)
evidence: direct
citation: Jane Doe, account of the family, 1 February 2026
assertions:
  - id: S0001-A01
    persons: [P0003]
    type: birth
    date: 'about 1955'
    place: Cork, Ireland
    value: Born
    confidence: family-knowledge
  - id: S0001-A02
    persons: [P0002, P0003]
    type: marriage
    date: '1979'
    place: Toledo, Lucas County, Ohio
    value: John Doe and Mary Roe married
    confidence: family-knowledge
```

Each entry is one fact about one or more people. The timelines on the site are made from these, so never write a fact twice.

## Everyday work

**When they give you a record or you find one:**

1. Take the next number from `python3 tools/next_id.py`. Copy `templates/source.yaml` to `data/sources/S####.yaml`. One record, one file.
2. Transcribe first and interpret second. Put the record's own words in `as_recorded`, even when they are wrong, and mark doubtful readings, `[Trevenna?]`. Say how sure you are in `confidence`.
3. Save the image as `media/S####-short-name.jpg`.
4. Update the story in `people/`, with the source after each claim, `[S0002]`. Don't write a timeline; the site adds it. Follow [the story guide](docs/STORY_GUIDE.md).
5. Run `python3 tools/update.py`, commit, `git pull --rebase` and push. If the site is online, that publishes it.
6. Tell them what the record says, what it changes, and what you couldn't read.

**When they ask you to find someone:** work through the open question in `questions/` or start one. Try the free records first, and log every page you open, including those with nothing. Show them the evidence before you attach new parents. Search sites in the browser they are signed in to, at a person's pace, and within each site's terms.

**When they ask for someone's story:** follow [docs/STORY_GUIDE.md](docs/STORY_GUIDE.md). For a longer piece about a family line, a move or a place, use [articles/STYLE.md](articles/STYLE.md).

**When they ask to put the site online:** follow [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

**When they have a tree in another program:** there is no importer. Treat it as a list of clues, enter the people they can vouch for as family knowledge, and work outwards from there.

**When they decide something:** write it in `PROMPTS.md`, so the next session knows.
