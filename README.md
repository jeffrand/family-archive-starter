# Family Archive starter

A home for your family history that keeps the proof next to the story. You record what each document says, in plain text files. The tools turn those files into a website: an article for every person, a family tree, a map of where your ancestors came from, and numbered footnotes that lead back to the record behind each fact.

It arrives with an invented family, the Alders and Penroses, so you can see everything working before you type a word.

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

## The guides

| Read this | When |
| --- | --- |
| [Getting started](docs/GETTING_STARTED.md) | First. Your own copy, your first people, your first record |
| [Deployment](docs/DEPLOYMENT.md) | You want the site online, with or without a login |
| [Privacy](docs/PRIVACY.md) | **Before you put anything online.** How living people are handled |
| [Methodology](METHODOLOGY.md) | You want to know how a fact gets in, and how sure "proven" is |
| [Data format](data/SCHEMA.md) | You are writing or editing the data files |
| [Tools](docs/TOOLS.md) | You need a command |
| [Working with an AI assistant](docs/AI_ASSISTANT.md) | You want Claude or another assistant to do some of the research |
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
| `BRIEF.md`, `CLAUDE.md` | The short version of the rules, for a helper or an AI assistant |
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
