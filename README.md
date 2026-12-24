# Family Archive starter

A home for your family history that keeps the proof next to the story. You record what each document says, in plain text files. The tools turn those files into a website: an article for every person, a family tree, a map of where your ancestors came from, and numbered footnotes that lead back to the record behind each fact.

It arrives with an invented family, the Alders and Penroses, so you can see everything working before you type a word.

## To do first: open three accounts

This is where most of the records are, so do it before you start.

- [ ] **[Ancestry](https://www.ancestry.com/c/allproducts): sign up for a paid membership.** A free account can't open most of the records. U.S. Discovery covers American records; choose World Explorer if your family's records are in other countries too. Memberships and free trials renew by themselves until you cancel, so note the date.
- [ ] **[FamilySearch](https://www.familysearch.org/en/help/helpcenter/article/how-do-i-create-a-free-familysearch-account): create a free account.** You need it to look at record images.
- [ ] **[WikiTree](https://www.wikitree.com/index.php?title=Special%3AUserlogin&type=signup): create a free account.** It is one shared family tree. Use it to find clues and the sources behind them, and look for the record itself before you rely on it.

Sign in to all three in your own browser. Never give your passwords to an agent or save them in this repository.

## The easiest way to start

Point your AI agent at this repository, and give it a brief account of the family history you know. With [Claude Code](https://claude.com/product/claude-code), or any agent that can run commands and edit files, it can be as short as this:

> Set up a family archive for me from https://github.com/jeffrand/family-archive-starter. Read its AGENTS.md first, and keep my copy private.
>
> Here is what I know. I'm Jane Doe, born 4 May 1980 in Dayton, Ohio. My father, John Doe, was born in 1952 in Toledo. My mother, Mary Roe, was born about 1955 in Cork, Ireland, and died in 2019. Dad's father was Walter Doe, a railway man, born around 1920, maybe in Pennsylvania. Mom's parents came over from Cork in the 1950s. I don't know their first names.

**Dates of birth and the places where people were born help most.** They are what tells your grandfather apart from everyone else with his name. After those, give full names, women's surnames before marriage, and dates and places of marriage and death. Go back as far as you can, and don't worry about gaps: "about 1920" and "maybe Pennsylvania" are useful. Say which parts you are unsure of.

The agent makes your private copy, puts the invented family aside, records what you told it as family knowledge, builds your site, and suggests which records to look for first. [Working with an AI assistant](docs/AI_ASSISTANT.md) covers what to ask for next.

Prefer to do it by hand? Carry on below.

## Keep your copy private

**This starter is public. Your copy should not be.** Choose **Use this template**, then **Create a new repository**, and pick **Private**. Don't fork it: a fork of a public repository is public too, and so is everything you add to it.

## See it in five minutes

You need [Python](https://www.python.org/downloads/) 3.10 or newer, and [Git](https://git-scm.com/downloads).

```sh
git clone https://github.com/YOU/YOUR-COPY.git family-archive
cd family-archive
python3 -m pip install -r requirements.txt
python3 tools/build_site.py
```

Now open `site/index.html` in your browser. On Windows, type `python` where these guides say `python3`.

## Make it yours

```sh
python3 tools/start_fresh.py Jane Doe F --living --site-name "The Doe Family" --tagline "Doe · Roe"
```

This moves the invented family to `examples/` and makes you person `P0001`. Then follow **[Getting started](docs/GETTING_STARTED.md)**, which takes you from there to a website your relatives can open.

## Put it online with Cloudflare

Once you have some family in it, you can give your relatives a web address. The free Cloudflare plan is enough for most families, and setup takes about 30 minutes, once:

1. Create a free [Cloudflare](https://dash.cloudflare.com/) account and connect your private repository to it.
2. Set the build command to `sh tools/build_public.sh` and the deploy command to `npx wrangler deploy`.
3. Add a sign-in page, so only the relatives you name can open the site. Until you do, anyone with the address can. Living people are left out of the website unless you change that setting.
4. Use your own web address if you have one.

After that, every change you push to `main` is published by itself. **[Deployment](docs/DEPLOYMENT.md)** has every step and setting. Or ask your agent:

> Follow docs/DEPLOYMENT.md, option B, to put my site on Cloudflare. Check first that no living person appears, and tell me when I need to click something.

## The guides

| Read this | When |
| --- | --- |
| [Getting started](docs/GETTING_STARTED.md) | You are setting up by hand. Your own copy, your first people, your first record |
| [Deployment](docs/DEPLOYMENT.md) | You want the site online, with or without a login |
| [Privacy](docs/PRIVACY.md) | **Before you put anything online.** How living people are handled |
| [Methodology](METHODOLOGY.md) | You want to know how a fact gets in, and how sure "proven" is |
| [Data format](data/SCHEMA.md) | You are writing or editing the data files |
| [Tools](docs/TOOLS.md) | You need a command |
| [Working with an AI assistant](docs/AI_ASSISTANT.md) | You are starting with an agent, or want one to do some of the research |
| [The map](docs/MAP.md) | A village is missing from the map or in the wrong place |
| [How it works](docs/ARCHITECTURE.md) | You want to change the website or the code |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Something went wrong |

## What is where

| Path | What it holds |
| --- | --- |
| `archive.yaml` | Your settings: site name, start person, privacy |
| `data/` | The facts: one small file per person, family and source |
| `people/` | The written story of each person |
| `sources/` | Longer transcriptions and assessments of records (optional) |
| `families/` | Notes about a family (optional) |
| `questions/`, `proofs/` | Open problems, and written arguments for hard conclusions |
| `articles/` | Family stories built from the records ([style guide](articles/STYLE.md)) |
| `media/` | Record images; portraits and photos go in `media/photos/` |
| `log/` | Every page and collection searched, including those that held nothing |
| `RESEARCH_QUEUE.md`, `RECORDS_REQUESTS.md` | What to work on next, and what to ask an archive for |
| `BRIEF.md`, `CLAUDE.md`, `AGENTS.md` | The short version of the rules, for a helper or an AI assistant |
| `templates/` | Blank forms to copy |
| `tools/`, `tests/` | The programs, and the tests that check them |
| `BURIALS.md`, `MEDIA.md`, `PAGES.md`, `articles/STATUS.md` | Lists made by the tools. Don't edit them by hand |
| `site/`, `dist/`, `exports/` | Built on your computer and never committed |

## Everyday use

1. Add a record: copy `templates/source.yaml` to `data/sources/`, and write down what it says.
2. Run `python3 tools/update.py`. It checks everything and rebuilds your copy of the site.
3. Commit and push. If you set up hosting, the website updates itself.

## License

The starter's tools, guides and example are under the [MIT license](LICENSE): use, change and share them, and keep the notice. The license covers the starter, not the family records, photos and stories you add to your own copy. The town coordinates have their own license, below.

## Credits

The map uses outlines from [Natural Earth](https://www.naturalearthdata.com/) (public domain) and the US Census, and town coordinates from [GeoNames](https://www.geonames.org/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), which asks you to keep this credit).
