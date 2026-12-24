# Pages visited

A running log of every repository, collection and page this research has looked at,
**including the ones that held nothing**. A negative result is a result: it stops the
next person repeating the search, and it is half of what tells you a record does not
exist rather than merely not having been found yet.

The machine-readable log is [log/pages-visited.csv](log/pages-visited.csv). This file
is generated from it by `python3 tools/pages_report.py` - do not edit it by hand.

## Totals

| Outcome | Pages | Meaning |
| --- | --- | --- |
| FOUND | 1 | evidence was taken from the page and is cited in a source file |
| INCONCLUSIVE | 1 | candidates found, none that could be accepted or ruled out |
| NOT FOUND | 1 | searched properly, the record was not there |

**3 pages logged in total.**

## By repository

| Repository | Found | Nothing there | Blocked | Other |
| --- | --- | --- | --- | --- |
| Example Archive | 1 | 1 | 0 | 1 |

## Everywhere we looked and found nothing

This is the part worth reading before starting a new search.

| Date | Repository | What was sought | Outcome | What happened |
| --- | --- | --- | --- | --- |
| 2026-01-15 | Example Archive | [Margaret Doyle aged 1 to 3 in County Cork](https://example.org/ireland-1901) | **INCONCLUSIVE** | Eleven candidates and nothing to tell them apart |
| 2026-01-15 | Example Archive | [Marriage of Joseph Alder and Hannah Firth 1885-1894](https://example.org/leeds-marriages) | **NOT FOUND** | Leeds index searched under Alder and Firth; Halifax not covered by this index |
