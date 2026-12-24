# Family stories (articles)

Narrative stories about the family's lines, written from the archive's records. They appear on
the family site under **Family stories** and on the page of every person they feature.

- [STYLE.md](STYLE.md): voice, citation rules, how to signal confidence, lengths, workflow.
- [TEMPLATE.md](TEMPLATE.md): copy this to start a new story.
- [STATUS.md](STATUS.md): generated list of stories and which ones need updating.
- `tools/articles.py`: research packets (`dossier`), validation (`check`), `stamp`, `status`,
  and `remap` (rewrites citations when source ids change).

## File format

`articles/A####-slug.md`: YAML front matter, then Markdown.

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | yes | `A####`, matching the file name |
| `title` | yes | headline |
| `type` | yes | `line-history`, `migration`, `life-in-records`, `in-history`, `place`, `mystery`, `did-you-know` |
| `line` | no | surname line, used to group stories |
| `summary` | yes | one or two sentences shown in lists and as the standfirst |
| `people` | yes | P ids the story is about: sources about them decide when it is stale |
| `written` | yes | date first written |
| `order` | no | sort order in lists (default 50) |
| `reviewed`, `sources_seen` | written by `stamp` | the date and the hash of every source the story was checked against |

In the body, `[S0003]` or `[S0003, S0004]` is a citation, `[Name](P0008)` links a person, and
`[title](A0002)` links another story. Images use the usual `![caption](../media/photos/file.jpg)`.
