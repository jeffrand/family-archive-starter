# Instructions for Claude

Read [BRIEF.md](BRIEF.md) and [data/SCHEMA.md](data/SCHEMA.md) before you change anything. They hold the rules of this archive.

- After every batch of work, run `python3 tools/update.py`. It must finish without errors before you commit.
- After changing anything in `tools/`, also run `python3 -m unittest discover -s tests`.
- Never commit `site/`, `dist/` or `exports/`.
- Never put a living person's details anywhere outside this repository. Never make the repository public, change `website_living_people`, deploy, or send a letter unless the owner asks for it.
- If `example_data` is `true` in `archive.yaml`, the people here are invented. Offer to run `tools/start_fresh.py`.
