# How it works

```
archive.yaml ─┐
data/*.yaml ──┤                      ┌─ site/index.html   (your copy, one file)
people/*.md ──┼─ tools/archive.py ─ tools/build_site.py
articles/ ────┤   (reads it all)     └─ dist/             (the website)
media/ ───────┘                                │
                                               └─ sh tools/build_public.sh, run by your host on every push
```

There is no database and no framework. Python reads the files, turns them into one block of JSON, and drops it into an HTML template. The browser does the rest.

## The parts

| File | Its job |
| --- | --- |
| `tools/archive.py` | The only code that knows the file format. Loads settings, people, families and sources, and builds each timeline. Every other tool goes through it |
| `tools/build_site.py` | Turns Markdown into HTML, numbers the footnotes, applies the privacy mode and writes the output |
| `tools/site_template.html` | The whole website: styles, page layouts, tree, search and relationship calculator |
| `tools/map/map.js` | The map: matches place names to points and draws the lines |
| `tools/map/places.js`, `basemap.js` | Coordinates and outlines. Made by `tools/map_source/build.js`, so don't edit them by hand |
| `tools/check_archive.py` | The rules, written as checks |
| `tools/articles.py` | Research packets for stories, and tracking which stories have gone stale |

## Ideas worth keeping if you change things

- **One fact, one place.** A fact lives in the source file that proves it. Timelines, infoboxes and lists are worked out from there. If you find yourself copying a fact, stop.
- **Family links live only in `data/families/`.** Parents, spouses and siblings are derived.
- **Nobody is the centre.** Relationships ("your great-grandmother") are worked out in the browser from whoever the visitor says they are.
- **Privacy is applied before the page is made**, not hidden with styling. What a mode removes is not in the files at all.
- **Birth and death shown in the infobox:** a `birth:` or `death:` conclusion in the person's file wins. Without one, the best assertion is used: proven beats probable, and a full date beats a year.

## Common changes

| You want to | Change |
| --- | --- |
| Rename the site | `archive.yaml` |
| Change colours or fonts | The `:root{...}` block at the top of `tools/site_template.html` |
| Add a page | Write a `pageSomething()` function in the template, add it to `route()`, and add a menu link |
| Show another field in the infobox | Add it to `field_html(...)` in `build_site.py`, and add an `infoRow(...)` in the template |
| Add a kind of fact | `EVENT_TYPES` in `tools/archive.py`, and the table in `data/SCHEMA.md` |
| Add a check | `tools/check_archive.py`: put it in `errors` if it must be fixed, or `review` if it is only worth a look |

Run `python3 -m unittest discover -s tests` afterwards, and open the site to look.

## Size

A build takes about a second for the example, and the same design has carried an archive of several thousand people. For the website, people and sources are split into files of about 8 MB. All of it loads when the site opens, so a very large archive is slow on a poor phone connection.
