# Documentation

[hemocyte.github.io](https://hemocyte.github.io) shows the pages that each project has in `docs/site/`.
[Its README](https://github.com/hemocyte/hemocyte.github.io#what-a-project-needs) says what has to be in there.
The site has the pages of the newest release, so a change on `main` shows up with the next one. As long as no
release has any pages, it shows those on `main`. The page `speed` is always from `main`, and shows up with the
next build of the site, which is once a day and after each release.

## Add a project

1. A repository from the [template](https://github.com/hemocyte/template) has the first pages and both jobs below.
   For another one, copy `docs/site/` from there and replace "Mytool", "mytool" and "What the program does" in it.
   Then add the jobs, and give `birgus.toml` an entry for each page with a version in it.
2. Choose the two colors in `docs/site/site.toml`, replace the logo in `docs/site/mark.svg`, and write the pages.
   [Run the site](https://github.com/hemocyte/hemocyte.github.io#look-at-it) with your copy to look at them.
3. Merge that. The pages have to be on `main` before the site can use them.
4. After the first release, add the project to [projects.toml](https://github.com/hemocyte/hemocyte.github.io/blob/main/projects.toml)
   of the site, in a pull request there. Before that release, the install commands lead nowhere. When it's merged,
   the pages are at `https://hemocyte.github.io/NAME/`.
5. Add a policy for the repository to [the App](#the-github-app), so that each release updates the site.
6. Give the repository that address as its `website` in [settings.toml](../settings.toml), and run
   `scripts/settings NAME --apply`. GitHub then shows it next to the description.

## Check the pages in CI

This job builds the whole site with the pages of the pull request. It fails if a page is wrong, or if a link or
an image is missing. Add it to `needs` and the list in the job `CI passed` too.

```yaml
docs:
  name: Documentation
  runs-on: ubuntu-24.04
  timeout-minutes: 10
  permissions:
    contents: read
  steps:
    - uses: actions/checkout@0123456789abcdef0123456789abcdef01234567 # v7.0.1
      with:
        persist-credentials: false
    - uses: hemocyte/.github/actions/check-docs@0123456789abcdef0123456789abcdef01234567 # v0.2.0
```

It uses the site as it is on `main`, so a change there can also make it fail.

## Update the site after a release

This job goes at the end of `release.yml`, after the one that publishes:

```yaml
site:
  name: Update the documentation
  needs: publish
  if: vars.SITE_APP_CLIENT_ID != ''
  runs-on: ubuntu-24.04
  timeout-minutes: 5
  permissions:
    id-token: write # to log in as the App
  steps:
    - uses: hemocyte/.github/actions/update-site@0123456789abcdef0123456789abcdef01234567 # v0.2.0
      with:
        client-id: ${{ vars.SITE_APP_CLIENT_ID }}
```

If it fails, the release is fine. The site is also built once a day, and
`gh workflow run deploy.yml --repo hemocyte/hemocyte.github.io` starts it by hand.

The job must not use the environment `release`. The App for releases trusts every job in it.

## The GitHub App

All projects share one private GitHub App, which can only start and stop workflows of the site. As with
[the Apps for releases](releasing.md#the-github-app), there's no key. An owner of the organization sets it up once:

1. Make the App in the settings of the organization, under "Developer settings". It has no webhook, can be
   installed "Only on this account", and can read and write "Actions". It needs nothing else.
2. Install it on the repository `hemocyte.github.io`, and on no other.
3. Set the Client ID for all repositories:
   `gh variable set SITE_APP_CLIENT_ID --org hemocyte --visibility all --body ID`

Then each project needs a policy in the App, under "Credentials" and "Workload federation". It has the repository
of the project, the workflow file `.github/workflows/release.yml`, the branch `main`, and the events `push` and
`workflow_dispatch`. An App can have 10 policies, so an eleventh project needs a second App.
