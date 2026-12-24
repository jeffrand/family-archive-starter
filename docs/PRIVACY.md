# Privacy: living people

An archive like this gathers birth dates, addresses, maiden names and family links in one place. That is what makes it useful, and it is also what an identity thief would want. Decide how to handle living people before you put anything online, and ask them. Your agent applies whatever you decide: tell it, for example, *"Show living people by name, but with birth years only."*

## Three places, three audiences

| Place | Who can see it | What it shows |
| --- | --- | --- |
| Your **repository** | You, and anyone you invite | Everything, including everything you have ever deleted |
| `site/index.html` | Whoever you hand the file to | Everything |
| The **website** (`dist/`) | Anyone with the address, unless you add [a login](DEPLOYMENT.md#3-add-the-login) | What `website_living_people` allows |

Keep the repository private, even though the starter it came from is public. Never add your family to a fork of the starter, because forks of a public repository are public. If you ever want to make it public, don't: publish the website instead.

## The setting

The agent keeps your choice in `archive.yaml`:

| `website_living_people` | What visitors see |
| --- | --- |
| `hide` (default) | Living people are left out. So are the sources about them, stories and paragraphs that name them, photos filed under them, their marriage details and the research queue. The tree keeps an unnamed "Living person" box so the generations still join up. |
| `limited` | Everyone is named, with their relatives and story. Exact birth dates become years, and street addresses in recent records are blanked. |
| `full` | Everything. Use it only behind a login. |

To see a choice before you make it, ask: *"Build me a trial copy with the limited setting, and open it."*

## Who counts as living

Someone is treated as living when:

- their file says `living: true`, or
- it says `living: unknown`, no death is recorded, and they were born within the last 100 years or have no dates at all. (With no dates, a parent who died over a century ago settles the matter the other way.)

`living: false` always shows the person, so write it only when you know. A child named in a family but without a file of their own is treated as `unknown`.

## What `hide` can and cannot do

Before writing the site, the tool searches every page and file name for the full name of each hidden person. If it finds one, it stops, writes nothing, and tells you where. That is a safety net and not a guarantee. It cannot catch:

- a nickname, a misspelling or a married name that isn't in the person's file
- someone who is described but not named ("their daughter, a dentist in Toledo")
- a face in a photo, or a name written on a scanned page
- a relative who isn't in the archive at all

So tell the agent who is in each photo you give it, and read the site yourself before you share the address.

## Never store these, for anyone living

Social Security or other national ID numbers, bank or card details, passwords, medical records. None of them proves a relationship, a date or a place. The checker fails if it sees something shaped like a US Social Security number, but it doesn't recognise the others.

When a record shows such a number, the agent transcribes the genealogy, leaves the number out, and crops or blacks it out in the saved image.

## Asking relatives

Tell living relatives what you are collecting and who can see it. If someone asks to be left out, take them out. Families also hold things people were never told, such as an adoption or a first marriage. Talk to the person before it goes on a page.

Privacy law differs from place to place, and publishing details about living people may be regulated where you or they live. This page is not legal advice.

## If something private gets out

Tell your agent: *"Take the site down now, then help me fix this."* The agent should:

1. **Take the site down first.** In Cloudflare, turn on Access for all traffic, or delete the Worker.
2. Fix the record or set `website_living_people: hide`, build, and check `dist/`.
3. Deploy again.
4. Remove older deployments, which can keep their own addresses.
5. If it also reached a public repository, make the repository private, then follow [GitHub's guide to removing sensitive data](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository). Deleting the file isn't enough, because it stays in the history.
6. If a password or key was exposed, have you change it. Removing it is not enough.
