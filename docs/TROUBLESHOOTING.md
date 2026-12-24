# Troubleshooting

**If this is your archive,** tell your agent what you see, in your own words. A screenshot helps. The rest of this page is for the agent.

## Running the tools

**`PyYAML is missing`**: run `python3 -m pip install -r requirements.txt`. If it says "externally managed environment", make a virtual environment first:

```sh
python3 -m venv .venv
. .venv/bin/activate        # Windows: .venv\Scripts\activate
python3 -m pip install -r requirements.txt
```

**`archive.yaml not found`**: you are in the wrong folder. `cd` to the top of the repository.

**`python3: command not found` on Windows**: type `python`.

## The checker

**YAML that does not parse**: the message gives the line. The usual causes:

- A value with a colon and a space in it needs quotes: `title: 'Census: the Doe household'`
- An apostrophe inside single quotes is doubled: `'O''Neil'`
- Spaces, never tabs, and the same indent for every item in a list

**person / source that does not exist**: a number was mistyped, or you cited a source before creating its file.

**source bundles several records**: give each record its own file.

**page talks about the research**: the person's page says something like "not yet found" or "added from Ancestry". Put that in `questions/` or the log, and leave the page to the person's life.

**PLAUSIBILITY** items are questions, not verdicts. People did marry at fifteen and live to 104. If the record is right, leave it.

**ARTICLE: story needs updating**: a source behind the story is new or changed. Reread the story, correct it if needed, then run `python3 tools/articles.py stamp A0001`.

## The site

**A person has no parents or children**: the link belongs in `data/families/`. Check `children:`.

**A photo doesn't show**: it goes in `media/photos/`, and the name starts with the person's number: `P0012-mary-roe-portrait.jpg`. A record image goes in `media/` and starts with the source number.

**Someone is missing from the website but is on the owner's copy**: they count as living. If they have died, record the death or set `living: false`. See [Privacy](PRIVACY.md#who-counts-as-living).

**`Nothing was written: living people would still be named`**: this is the safety net. It lists where. Reword the text or rename the file.

**The map puts someone in the wrong place**: see [the map guide](MAP.md).

**The owner still sees the old version**: reload with Shift held down, and compare the build date at the bottom of the menu.

## Deploying

**The Cloudflare build fails straight away**: the project's name must be the same as `name` in `wrangler.jsonc`.

**`pip` or Python errors in the build log**: set a build variable `PYTHON_VERSION` to `3.13` under **Settings > Build**.

**`Asset too large`**: a file in `media/` is over 25 MiB. Save a smaller copy.

**`wrangler` can't find `dist`**: the build command is missing. It is `sh tools/build_public.sh`.

## Git

**`git push` is rejected**: someone else pushed first. Commit your work, then `git pull --rebase`, then `git push`.

**A conflict in `BURIALS.md`, `MEDIA.md`, `PAGES.md` or `articles/STATUS.md`**: these are generated. Accept either side, run `python3 tools/update.py`, and commit the result.
