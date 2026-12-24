# Family Archive starter

A home for your family history that keeps the proof next to the story, built and looked after by your AI agent. You tell the agent what your family knows and decide what is right. It finds the records, writes down what each one says, and turns them into a website: an article for every person, a family tree, a map of where your ancestors came from, and numbered footnotes that lead back to the record behind each fact.

It arrives with an invented family, the Alders and Penroses, so there is a working example to look at first.

## To do first: open three accounts

This is where most of the records are, so do it before you start. Your agent can't do this part for you.

- [ ] **[Ancestry](https://www.ancestry.com/c/allproducts): sign up for a paid membership.** A free account can't open most of the records. U.S. Discovery covers American records; choose World Explorer if your family's records are in other countries too. Memberships and free trials renew by themselves until you cancel, so note the date.
- [ ] **[FamilySearch](https://www.familysearch.org/en/help/helpcenter/article/how-do-i-create-a-free-familysearch-account): create a free account.** You need it to look at record images.
- [ ] **[WikiTree](https://www.wikitree.com/index.php?title=Special%3AUserlogin&type=signup): create a free account.** It is one shared family tree. Use it to find clues and the sources behind them, and look for the record itself before you rely on it.

Sign in to all three in your own browser. Never give your passwords to an agent or save them in this repository.

## Start by telling your agent what you know

Point your AI agent at this repository, and give it a brief account of the family history you know. With [Claude Code](https://claude.com/product/claude-code), or any agent that can run commands and edit files, it can be as short as this:

> Set up a family archive for me from https://github.com/jeffrand/family-archive-starter. Read its AGENTS.md first, and keep my copy private.
>
> Here is what I know. I'm Jane Doe, born 4 May 1980 in Dayton, Ohio. My father, John Doe, was born in 1952 in Toledo. My mother, Mary Roe, was born about 1955 in Cork, Ireland, and died in 2019. Dad's father was Walter Doe, a railway man, born around 1920, maybe in Pennsylvania. Mom's parents came over from Cork in the 1950s. I don't know their first names.

**Dates of birth and the places where people were born help most.** They are what tells your grandfather apart from everyone else with his name. After those, give full names, women's surnames before marriage, and dates and places of marriage and death. Go back as far as you can, and don't worry about gaps: "about 1920" and "maybe Pennsylvania" are useful. Say which parts you are unsure of.

The agent makes your private copy, puts the invented family aside, records what you told it as family knowledge, builds your site and opens it for you, and suggests which records to look for first. You don't need to type any commands or edit any files.

## Then just ask

> Find records for my grandfather Walter Doe, and show me what you found before you attach his parents.

> Here is a photo of my grandmother's death certificate. Add it.

> Put my site online with Cloudflare, so that only the relatives I name can open it.

[Working with your agent](docs/GETTING_STARTED.md) has more to ask for, and what to check yourself.

## Putting it online

Ask your agent. It sets up Cloudflare and connects it to your GitHub repository, and from then on every change is published by itself. You need free [GitHub](https://github.com/signup) and [Cloudflare](https://dash.cloudflare.com/sign-up) accounts. Your part is to sign in, approve the access the agent asks for, and say who may see the site. Living people are left out of the website unless you decide otherwise.

## Keep your copy private

This starter is public, and your copy must not be. The agent is told to make yours private and to check before it uploads anything. Don't press **Fork** on this page: a fork of a public repository is public too, and so is everything added to it.

## The guides

For you:

| Read this | When |
| --- | --- |
| [Working with your agent](docs/GETTING_STARTED.md) | First. What to say, and what stays your decision |
| [Privacy](docs/PRIVACY.md) | **Before you put anything online.** How living people are handled |
| [Methodology](METHODOLOGY.md) | You want to know how a fact gets in, and how sure "proven" is |

For your agent, which finds them by itself:

| Guide | What it covers |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Setting up an archive, and everyday work |
| [Brief](BRIEF.md) | The rules in short |
| [Story guide](docs/STORY_GUIDE.md) | Writing a person's life story |
| [Deployment](docs/DEPLOYMENT.md) | Putting the site online and adding a login |
| [Data format](data/SCHEMA.md) | Every field in the data files |
| [Tools](docs/TOOLS.md) | Every command |
| [The map](docs/MAP.md) | Adding a village the map doesn't know |
| [How it works](docs/ARCHITECTURE.md) | Changing the website or the code |
| [Troubleshooting](docs/TROUBLESHOOTING.md) | Error messages and what fixes them |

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
| `BRIEF.md`, `CLAUDE.md`, `AGENTS.md` | The rules and steps your agent follows |
| `templates/` | Blank forms the agent copies |
| `tools/`, `tests/` | The programs, and the tests that check them |
| `BURIALS.md`, `MEDIA.md`, `PAGES.md`, `articles/STATUS.md` | Lists made by the tools |
| `site/`, `dist/`, `exports/` | Built by the agent and never committed |

## License

The starter's tools, guides and example are under the [MIT license](LICENSE): use, change and share them, and keep the notice. The license covers the starter, not the family records, photos and stories you add to your own copy. The town coordinates have their own license, below.

## Credits

The map uses outlines from [Natural Earth](https://www.naturalearthdata.com/) (public domain) and the US Census, and town coordinates from [GeoNames](https://www.geonames.org/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), which asks you to keep this credit).
