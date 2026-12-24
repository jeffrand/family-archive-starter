# Deployment: putting the site online

**If this is your archive,** ask your agent:

> Put my site online with Cloudflare, so that only the people on this list can open it. Tell me when you need me to approve something.

Your part is to have free [GitHub](https://github.com/signup) and [Cloudflare](https://dash.cloudflare.com/sign-up) accounts, sign in, approve what the agent asks for, and say who may see the site. After that, every change to the archive is published by itself, and you never need to open Cloudflare again. Read [Privacy](PRIVACY.md) before you choose who can see it.

**The rest of this page is for the agent.**

## How it works

The website is a folder of plain files, `dist/`, served by a Cloudflare Worker. Cloudflare is connected to the private GitHub repository: each push to `main` makes it run `sh tools/build_public.sh` and then `npx wrangler deploy`. There is no database or server program. The free plan is enough for most families.

A private repository does **not** make the website private. Without a login, anyone who has the address can read it.

## Before you begin

1. Settle two things with the owner: who may open the site (a list of email addresses, or everyone), and whether they have a domain they want to use.
2. Leave `website_living_people: hide` in `archive.yaml`. The first deploy is public until the login is on.
3. Confirm that the GitHub repository is private and up to date.
4. Build and check what a stranger would see:

   ```sh
   python3 tools/check_archive.py     # must say 0 errors
   sh tools/build_public.sh           # builds dist/
   python3 -m http.server 8000 --directory dist
   ```

   Search the site at <http://localhost:8000> for each living person by name. They must not be there. Then stop the server.

## 1. Get access to Cloudflare

Use whichever of these you have. The owner approves it in their browser. Never ask for their password.

- **On the owner's computer:** run `npx wrangler login`. A browser page opens, and the owner chooses **Allow**. This needs [Node.js](https://nodejs.org/); install it if it is missing.
- **Cloudflare's tools for agents:** see [Cloudflare's agent setup](https://developers.cloudflare.com/agent-setup/claude-code/). The owner approves the permissions once.
- **A browser you can control,** where the owner is signed in to Cloudflare. Use it for the dashboard steps below.
- **No browser, such as a cloud session:** have the owner create an API token from the **Edit Cloudflare Workers** template, limited to their account, and save it as a secret named `CLOUDFLARE_API_TOKEN` in your environment's settings. A token must never go in the chat or the repository.

## 2. Name the site and publish it once

In `wrangler.jsonc`, set `"name"` to a name of the owner's choosing, in lower-case letters, numbers and dashes. It becomes part of the web address. Commit and push, then:

```sh
npx wrangler deploy
```

It prints the address, which ends in `workers.dev`.

## 3. Add the login

Do this straight after the first deploy, unless the owner wants the site open to everyone. [Cloudflare Access](https://developers.cloudflare.com/workers/configuration/cloudflare-access/) puts a sign-in page in front of the whole site.

- **In the dashboard:** open the Worker under **Workers & Pages**, then its **Access** tab. Choose **Protect this Worker behind Access**, then **All traffic**, which also covers a custom domain and preview copies. Choose or create a policy that allows the owner's list of email addresses, then **Apply Access**.
- **With the API:** create a `self_hosted` Access application whose destination has type `worker` and this Worker's ID, with an `allow` policy for the listed email addresses. The page linked above has the current request. The token needs permission to manage Access applications, which the Workers template doesn't include.

If Cloudflare first asks for Zero Trust to be set up, the owner has to approve that.

**Test it.** Request the address signed out: the answer must be a sign-in page, with none of the site in it. Then ask the owner to sign in as someone on the list.

## 4. Connect it to GitHub

This is what makes every push publish itself. In the dashboard, open the Worker, then **Settings > Builds > Connect**, and choose GitHub. The first time, the owner approves Cloudflare's GitHub app: have them give it **only** this repository. Then set:

| Setting | Value |
| --- | --- |
| Production branch | `main` |
| Build command | `sh tools/build_public.sh` |
| Deploy command | `npx wrangler deploy` |
| Root directory | leave as it is |
| Builds for other branches | off, so unfinished work isn't published |

The Worker's name must be the same as `name` in `wrangler.jsonc`, or the build fails.

Once the GitHub app is approved, the same can be done with the [Builds API](https://developers.cloudflare.com/workers/ci-cd/builds/api-reference/).

**Test it.** Push a small change, wait for the build to finish, and check that the live site has the new build date, at the bottom of its menu.

## 5. Use the owner's own address (optional)

The domain must be on the same Cloudflare account. In `wrangler.jsonc`, add a comma after the `assets` line and then:

```jsonc
"routes": [{ "pattern": "family.example.com", "custom_domain": true }]
```

Commit and push. Then repeat the signed-out test on the new address.

## 6. Finish

- [ ] The repository is private
- [ ] `check_archive.py` reports 0 errors
- [ ] The login is on and tested, or the owner chose an open site and `website_living_people` is `hide`
- [ ] Signed out, a living relative's name finds nothing on the live site
- [ ] A push to `main` publishes by itself

Give the owner the address, and tell them who can open it and whether living people appear. Note both decisions in `PROMPTS.md`, and put the address there too.

Only after the login test passes, and only if the owner asks, set `website_living_people` to `limited` or `full`, commit and push. If the login is ever removed, set it back to `hide` **first**, and wait for that build to finish.

## Looking after it

- **Updating:** push to `main`. Run `python3 tools/update.py` first: GitHub's own check is separate, and Cloudflare publishes whether or not it passes.
- **Undoing a bad update:** `git revert` the commit and push. If it is urgent, go back to an earlier version in the Worker's **Deployments** list, or with `npx wrangler rollback`.
- **Something private got out:** follow [the steps in Privacy](PRIVACY.md#if-something-private-gets-out) at once.
- **Limits:** Cloudflare refuses any single file over **25 MiB**. The build splits the data to stay under it, but shrink a very large scan in `media/`. The free plan allows **20,000 files** per site. ([Current limits](https://developers.cloudflare.com/workers/platform/limits/).)

These steps follow Cloudflare's documentation as of December 2026. If a name or button has changed, go by the linked pages, and correct this one.

## If they don't want it online

Open `site/index.html` on their computer. For a family gathering, build a folder that works from a USB stick with no internet:

```sh
python3 tools/build_site.py --website --living full --out dist-family
```

It holds everything about everyone, so tell them to treat the stick like a diary. Delete the folder afterwards, and never commit it.

## If they use another host

Any static host works. The build command is `sh tools/build_public.sh` (Python 3.10 or newer), and the folder to publish is `dist`. GitHub Pages [is public even when the repository is private](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site), so use it only with `hide`.
