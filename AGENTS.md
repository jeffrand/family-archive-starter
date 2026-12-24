# Instructions for AI agents

The working rules are in [CLAUDE.md](CLAUDE.md), [BRIEF.md](BRIEF.md) and [data/SCHEMA.md](data/SCHEMA.md). They apply to every agent. Read them before you change anything.

## Setting up an archive for someone new

Use this when someone points you at the starter and tells you about their family.

Begin by asking whether they have a paid Ancestry membership and free accounts at FamilySearch and WikiTree. If any is missing, point them to [the to-do list in the README](README.md#to-do-first-open-three-accounts). They sign up, pay and sign in themselves; never ask for a password. Don't wait for the accounts: every step below works without them.

1. **Make a private copy first.** Never put family details in the public starter, or in a fork of it, because forks of a public repository are public. If you are already in the person's own private copy, go to step 2. Otherwise clone the starter and cut its link to the original:

   ```sh
   git clone https://github.com/jeffrand/family-archive-starter family-archive
   cd family-archive
   git remote remove origin
   ```

   If you can create repositories for them, make a private one, for example with `gh repo create family-archive --private --source . --remote origin`. If you can't, carry on locally and ask them to create an empty private repository when you finish. Before every first push, confirm that the repository is private.

2. **Install and put the example aside.** Person `P0001` is the person whose ancestors are being traced, usually the one talking to you.

   ```sh
   python3 -m pip install -r requirements.txt
   python3 tools/start_fresh.py Jane Doe F --living --site-name "The Doe Family" --tagline "Doe · Roe"
   ```

   Use `U` if they haven't said male or female. If they have a repository, put its address in `repo_url` in `archive.yaml`.

3. **Save their account as a source.** Write what they told you, in their words, as one source with `type: family knowledge`, following [Getting started, step 5](docs/GETTING_STARTED.md#5-write-down-what-the-family-already-knows). If they passed on accounts from several relatives, make one source for each.

4. **Create the people and families** with `tools/newperson.py`, and link children in `data/families/`. Record each birth date and birthplace as a claim that cites the source. Keep "about" and "maybe" as they said them. Pass `--living` or `--deceased` only when they told you or it is certain; otherwise leave both out, which keeps the person off the website.

5. **Never fill a gap with a guess.** Don't create a person whose name isn't known. Write the gap as a question in `questions/` or in `RESEARCH_QUEUE.md`.

6. **Check and commit.** Run `python3 tools/update.py`, fix any errors, and commit. Push only to their private repository.

7. **Report back briefly.** Show the family as you recorded it, so they can correct it, and say where to open the site (`site/index.html`). Then ask for the few missing facts that would help most, starting with birth dates and birthplaces, and suggest the first three records to look for.

Don't deploy the website, contact anyone, or start searching record sites until they ask.
