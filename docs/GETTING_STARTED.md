# Getting started

**The easiest way to start is to let an AI agent do this page for you.** Point it at the starter repository and give it a brief account of the family history you know, especially dates of birth and the places where people were born. There is [an example to copy](../README.md#the-easiest-way-to-start).

Either way, first [open accounts at Ancestry (paid), FamilySearch and WikiTree](../README.md#to-do-first-open-three-accounts).

The rest of this page is the same setup by hand. By the end you will have your own archive with a few people, one real record, and a site you can open. Allow an evening.

## 1. Get your own private copy

Keep your copy **private**. It will hold details about living relatives, and Git remembers everything you ever commit, even after you delete it.

**From GitHub:** open the starter repository, choose **Use this template**, then **Create a new repository**, and pick **Private**. Your copy starts with a clean history and has no connection to the original. Don't use **Fork**: a fork of a public repository is always public.

**If you were given a zip file:** unpack it, then, inside the folder:

```sh
git init -b main
git add -A
git commit -m "Start from the family archive starter"
```

Create an empty **private** repository on GitHub, and follow the "push an existing repository" lines it shows you.

## 2. Look around the example

```sh
git clone https://github.com/YOU/YOUR-COPY.git family-archive
cd family-archive
python3 -m pip install -r requirements.txt
python3 tools/build_site.py
```

Open `site/index.html`. Try these:

- Under **Who are you?**, pick Nora Alder. Every page now says how that person is related to her.
- Open **Henry Alder**. Two records disagree about his birth year. See how the page states the answer, mentions the doubt, and footnotes both.
- Click a footnote, and you land on the record.
- Open the **Ancestor map** and press Play.

## 3. Put the example aside

```sh
python3 tools/start_fresh.py Jane Doe F --living --site-name "The Doe Family" --tagline "Doe · Roe"
```

Give your own first name, surname, and `M`, `F` or `U`. The example moves to `examples/alder-family/`, where you can still copy from it.

Then open `archive.yaml` and put your repository's address in `repo_url`, so each page links to its data file. Leave `website_living_people: hide` alone until you have read [Privacy](PRIVACY.md).

## 4. Add your parents

A person is created with `newperson.py`. `new` takes the next free number. A family is created the first time you name it.

```sh
python3 tools/newperson.py new john-doe  John Doe  M --living --spouse-in F0001
python3 tools/newperson.py new mary-roe Mary Roe F --deceased --spouse-in F0001
```

Say `--living` or `--deceased` when you know. If you leave both out, the person is kept off the website until their dates show they can't be living.

Women are recorded under their birth surname. A married surname goes in `married_surname:` in the person's file.

Now make yourself their child. Open `data/families/F0001.yaml` and add your number:

```yaml
children: [P0001]
```

This is the only place family links live. For your grandparents, start families `F0002` and `F0003`, and list your parents as the children.

## 5. Write down what the family already knows

What you and your relatives remember is evidence too. It is simply marked as memory. Create `data/sources/S0001.yaml`:

```yaml
id: S0001
created: '2026-02-01T10:00:00Z'
updated: '2026-02-01T10:00:00Z'
title: Conversation with Jane Doe, 1 February 2026
type: family knowledge
information: secondary (told from memory)
evidence: direct
citation: Jane Doe, conversation about the family, 1 February 2026
assertions:
  - id: S0001-A01
    persons: [P0003]
    type: birth
    date: '1954-06-11'
    place: Toledo, Lucas County, Ohio
    value: Born
    confidence: family-knowledge
  - id: S0001-A02
    persons: [P0002, P0003]
    type: marriage
    date: '1979'
    place: Toledo, Lucas County, Ohio
    value: John Doe and Mary Roe married
    confidence: family-knowledge
```

Each entry under `assertions:` is one fact about one or more people. The timelines on the site are made from these, so you never type a fact twice.

Do this with your oldest living relative first. They are quicker than any database, and they won't always be there to ask.

## 6. Add your first real record

Pick something you can hold or look up: a birth certificate, a census page, a headstone.

1. Run `python3 tools/next_id.py` to see the next free source number.
2. Copy `templates/source.yaml` to `data/sources/S0002.yaml` and fill it in. One record, one file.
3. Save the image as `media/S0002-short-name.jpg`. Starting the name with the source number is what connects them.
4. Write what the record says word for word in `as_recorded`, even when it is wrong. Say how sure you are in `confidence`.

[The data format](../data/SCHEMA.md) lists every field.

## 7. Check, look, commit

```sh
python3 tools/update.py
```

It stops and names the file if something doesn't add up, such as a child born before its mother. **Errors** must be fixed. **Review** items are a to-do list, not mistakes. Reload `site/index.html`, and when you like what you see:

```sh
git add -A
git commit -m "Add Mary Roe's birth certificate"
git push
```

## 8. Write a few lines about someone

Open that person's file in `people/`. Write what is known in plain sentences, with the source after each claim:

```markdown
# Mary Roe

Mary Roe taught piano in Toledo for thirty years [S0002].

## Biography

...

## What is uncertain

Two records disagree about her middle name [S0002, S0004].
```

Don't type a timeline. The site adds it.

## Where next

- [Put it online](DEPLOYMENT.md), after reading [Privacy](PRIVACY.md).
- Read [Methodology](../METHODOLOGY.md) before your first hard question. It will save you from attaching the wrong family.
- If you already have a tree on Ancestry or in another program, there is no importer here. Enter the people you can prove, starting from yourself, and treat the old tree as a list of clues.
