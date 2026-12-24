# Tools

**If this is your archive,** tell your agent what you want, and it picks the command. The rest of this page is for the agent.

Run every command from the top folder of the repository.

## The three you will use most

| Command | What it does |
| --- | --- |
| `python3 tools/update.py` | Checks everything, rebuilds the generated lists and your copy of the site. Run it after every batch of work. `--no-build` skips the site |
| `python3 tools/newperson.py new jane-doe Jane Doe F` | Creates a person. Add `--child-of F0002`, `--spouse-in F0003`, `--living` or `--deceased`, or a one-line summary in quotes |
| `python3 tools/next_id.py` | Prints the next free number for each kind of record |

## Checking

`python3 tools/check_archive.py` reads every file and prints two lists.

- **Errors** break the archive, and the command fails: a file that doesn't parse, a number that points nowhere, a source that bundles several records, a page that talks about the research instead of the person, something shaped like a Social Security number.
- **Review** items are worth a look: a claim with no source, a story whose sources have changed, and anything implausible, such as a mother aged nine, a wedding after a funeral, or two birth years with no recorded decision.

## Building the site

| Command | Result |
| --- | --- |
| `python3 tools/build_site.py` | `site/index.html`: the owner's copy, everyone shown |
| `python3 tools/build_site.py --website` | `dist/`: the folder to put online. Living people are treated as `archive.yaml` says |
| `sh tools/build_public.sh` | The same as `--website`, starting clean and installing what it needs. Your host runs this |

Options: `--living hide|limited|full`, `--out FOLDER`, `--no-stubs` (leave out children who are named in a family but have no file).

## Stories

| Command | What it does |
| --- | --- |
| `python3 tools/articles.py dossier --surname Doe --from P0001` | Prints every known fact, with sources, for a surname line. `--people P0004,P0007` picks people instead. Add `--verbose` for the original wording |
| `python3 tools/articles.py check` | Finds uncited paragraphs, broken links, and stories whose sources have changed |
| `python3 tools/articles.py stamp A0001` | Records that you have checked the story against today's sources |
| `python3 tools/articles.py status` | Rewrites `articles/STATUS.md` |
| `python3 tools/articles.py remap ids.yaml` | Rewrites citations after you renumber sources (`S0004: S0101`, or a list) |

## Lists made for you

| Command | Writes | From |
| --- | --- | --- |
| `python3 tools/burials.py` | `BURIALS.md`: who is buried where, and whose grave is still to find | `burial:` in each person file |
| `python3 tools/media_index.py` | `MEDIA.md`: every source, and whether its image is saved | `data/sources/`, `media/` |
| `python3 tools/pages_report.py` | `PAGES.md`: everything searched, with the empty results listed | `log/pages-visited.csv` |

## Taking your data elsewhere

`python3 tools/export.py` writes two files to `exports/`:

- `family.ged`, in GEDCOM 7, the format genealogy programs exchange. Some programs and websites still read only version 5.5.1, so check that yours accepts version 7.
- `genealogy.sqlite`, a database for your own questions.

Both hold **everyone, living people included**. They are never committed. Don't upload the GEDCOM file to a public tree site without removing living people there.

## Once only

`python3 tools/start_fresh.py` puts the example family aside. See [AGENTS.md](../AGENTS.md#setting-up-an-archive-for-someone-new).

## Tests

`python3 -m unittest discover -s tests` checks the tools on a temporary copy of the example family. Run it after changing anything in `tools/`.
