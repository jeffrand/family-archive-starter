# Deployment: putting your site online

The website is a folder of plain files called `dist/`. Any web host can serve it. There is no database and no server program to look after.

Choose one:

| Option | Who can open it | Cost | Effort |
| --- | --- | --- | --- |
| **A. Don't deploy** | You, on your own computer | Free | None |
| **B. Cloudflare Workers** (recommended) | Anyone with the address, or only people you name | The free plan is enough for most families | About 30 minutes |
| **C. Any other static host** | Depends on the host | Varies | Varies |

Read [Privacy](PRIVACY.md) first. In short: **a private repository does not make the website private.** Unless you add a login, anyone who has the address can read the site.

## Before you deploy

```sh
python3 tools/check_archive.py     # must say 0 errors
sh tools/build_public.sh           # builds dist/
python3 -m http.server 8000 --directory dist
```

Open <http://localhost:8000> and read the site as a stranger would. Look up a living relative by name. With the default setting they should not be there. Press Ctrl+C to stop.

(`sh` is built in on Mac and Linux. On Windows, use the Git Bash window that comes with Git.)

## A. Use it without deploying

Run `python3 tools/build_site.py` and open `site/index.html`. To carry it to a family gathering, build the folder with everyone in it and copy that:

```sh
python3 tools/build_site.py --website --living full --out dist-family
```

`dist-family/index.html` works from a USB stick with no internet. It holds everything about everyone, so treat the stick like a diary, and delete the folder afterwards rather than committing it.

## B. Cloudflare Workers

Once this is set up, every push to `main` rebuilds and publishes the site. The steps follow [Cloudflare's guide](https://developers.cloudflare.com/workers/ci-cd/builds/) as of December 2026. If a button has been renamed since, look there.

### 1. Name your site

In `wrangler.jsonc`, change `"name": "family-archive"` to a name of your own, using lower-case letters, numbers and dashes. It becomes part of the web address. Commit and push.

### 2. Connect the repository

1. Create a free account at [dash.cloudflare.com](https://dash.cloudflare.com/).
2. Open **Workers & Pages**, choose **Create application**, then **GitHub**.
3. Sign in to GitHub when asked, and give Cloudflare access to **only** your archive repository.
4. Choose the repository and set:

| Setting | Value |
| --- | --- |
| Project name | exactly the `name` in `wrangler.jsonc`, or the build fails |
| Production branch | `main` |
| Build command | `sh tools/build_public.sh` |
| Deploy command | `npx wrangler deploy` |
| Root directory | leave as it is |

5. Choose **Save and Deploy**. When it finishes, Cloudflare shows the address, which ends in `workers.dev`.

**This first deploy is public**, which is why `website_living_people` starts as `hide`. Add the login (step 3) before you change that setting.

### 3. Add a login (recommended)

[Cloudflare Access](https://developers.cloudflare.com/workers/configuration/cloudflare-access/) puts a sign-in page in front of the whole site.

1. In **Workers & Pages**, choose your Worker, then its **Access** tab.
2. Choose **Protect this Worker behind Access**, then **All traffic**. This covers the main address, any domain of your own, and preview copies.
3. Under **Authentication policy**, choose or create the policy that says who may come in. For a family, that is a policy allowing a list of email addresses. You may first be asked to turn on Zero Trust for your account.
4. Choose **Apply Access**.

**Test it.** Open the address in a private browser window. You should see a sign-in page and none of the site. Sign in as someone on the list, and then try an address that isn't.

Once the test passes, you can show living relatives to the people you let in: set `website_living_people: full` (or `limited`) in `archive.yaml`, commit, and push.

If you ever remove the login, set it back to `hide` **first** and wait for that build to finish.

### 4. Turn off branch previews, or protect them

Cloudflare can publish a preview copy for branches other than `main`. "All traffic" in step 3 protects those too. If you skipped the login, go to **Settings > Build** and turn off builds for non-production branches, so half-finished work isn't published.

### 5. Use your own address (optional)

The domain must be on the same Cloudflare account. In `wrangler.jsonc`, add a comma after the `assets` line and then:

```jsonc
"routes": [{ "pattern": "family.example.com", "custom_domain": true }]
```

Commit and push. Then repeat the private-window test on the new address.

### Deploying by hand instead

With [Node.js](https://nodejs.org/) installed, you can publish from your computer without connecting GitHub:

```sh
sh tools/build_public.sh
npx wrangler login
npx wrangler deploy
```

### Limits to know about

- Cloudflare refuses any single file over **25 MiB**. The build splits the data to stay under it, but a very large scan in `media/` can still be refused. Shrink it.
- The free plan allows **20,000 files** per site. ([Current limits](https://developers.cloudflare.com/workers/platform/limits/).)

## C. Another host

Give the host these two facts:

- **Build command:** `sh tools/build_public.sh` (needs Python 3.10 or newer)
- **Folder to publish:** `dist`

Or build it yourself and upload the contents of `dist/`. The file `dist/_headers`, which asks search engines to stay away, is understood by Cloudflare and Netlify. Other hosts ignore it, though every page also carries the same request itself.

**GitHub Pages:** from a private repository it needs a paid GitHub plan, and [the site is public even when the repository is private](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site). Use it only with `hide`.

## After it is live

- **Updating:** push to `main`. Allow a few minutes, then reload. The build date is at the bottom of the site's menu.
- **Undoing a bad update:** `git revert` the commit and push. For something urgent, use the **Deployments** list on your Worker in Cloudflare to go back to an earlier version.
- **Something private got out:** follow [the steps in Privacy](PRIVACY.md#if-something-private-gets-out).
- **Checks:** GitHub runs `.github/workflows/check.yml` on every push and emails you if a record is broken. It is separate from the deploy: Cloudflare publishes whether or not that check passes, so run `python3 tools/update.py` before you push.
- **Backups:** the repository is the archive. Anyone with a clone has a full backup, so keep one on a second computer or drive.

## Checklist

- [ ] The repository is private
- [ ] `check_archive.py` reports 0 errors
- [ ] `website_living_people` is `hide`, or a login is in place and tested
- [ ] A living relative's name, searched for on the live site while signed out, finds nothing
- [ ] The name in `wrangler.jsonc` matches the project in Cloudflare
