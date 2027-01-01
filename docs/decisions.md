# Decisions about the organization

What counts for all repositories, and why. Decisions about one project are in its own `docs/decisions.md`.

## Repositories

- **All are public.** On GitHub's free plan, private ones have no rulesets, and can't share their actions with
  public ones.
- **Shared setup is here, as small actions.** Each project keeps its own jobs, permissions and publishing, so
  that the proof of where a program was built names its own repository.
- **Settings are in `scripts/settings`,** the same for all repositories, which `settings.toml` lists. The
  script compares them with GitHub. Only the maintainer applies them.
- **Outside contributors** can have 3 open pull requests at a time in all repositories together. After the
  first one is merged, there's no limit in that repository. This keeps floods of automatic pull requests away.

## Licenses

- **MIT** for our own programs and for shared actions.
- **GPL, version 3** for Limulus and Pagurus, because they're ports of programs with that license.

## Releases

- **Birgus makes them.** The maintainer decides when, by merging the pull request of the release.
- **Each project has its own GitHub App for releases**, without a stored key. A problem in one project then
  can't release another.
- **Each release gets its speed measured**, by hand, because the computers of GitHub vary too much and have no
  graphics card. CI only reminds, so that an urgent fix doesn't have to wait.
- **Released files can't be changed.** A mistake is fixed with a new version.

## Documentation

- **One site for all projects**, in its own repository. It fetches the pages of the newest release, so that
  they match the program people have.
- **The speed page is from `main`**, because it names the version that was measured. New numbers don't need a
  release then.
- **Each project owns its pages.** The site owns the look, so that one project can't break another.

## Agents

- **Rules and skills are copied into each repository**, by a script and with pull requests. A plugin has to be
  installed by each person, and doesn't reach every kind of session.
- **Problems with Blood are issues here**, for all projects together, because the same problem often affects
  several.
