# Shared setup of Hemocyte

This repository has what the repositories of [Hemocyte](https://github.com/hemocyte) share. It's public because
GitHub needs that for the default files, and for actions that public repositories use.

## Actions

| Action | What it does |
| --- | --- |
| [setup-blood](actions/setup-blood) | Installs the version of Blood that `workspace.blood` names, on Linux and macOS |
| [check-docs](actions/check-docs) | Builds the documentation site with the pages of a pull request, and fails if one is wrong |
| [update-site](actions/update-site) | Starts the build of the documentation site after a release |
| [restart-run](actions/restart-run) | Restarts jobs that failed only because GitHub had no machine free |
| [check-shared](actions/check-shared) | Fails if somebody changed the shared rules or skills for agents by hand |

Use them by the full commit of a release, as GitHub requires here. Dependabot opens pull requests for newer ones.

```yaml
- uses: hemocyte/.github/actions/setup-blood@0123456789abcdef0123456789abcdef01234567 # v0.1.0
```

They're actions and not whole workflows, so the jobs keep their names, permissions and environments in the
repository that uses them.

## Rules and skills for agents

The rules in [AGENTS.md](AGENTS.md) between the two comments, and the skills in `.claude/skills` that start with
`hemocyte-`, are for all repositories. Each has a copy, which names the release it's from. To change one:

1. Change it here, and release that.
2. Run `scripts/shared open`, which opens a pull request in each repository with an older copy. With names, such as
   `scripts/shared open pagurus`, it only does those.

A repository gets its first copy with `scripts/shared copy FOLDER`. Then take out what its own `AGENTS.md` says
twice, and add `check-shared` to its CI.

## Default files

GitHub shows these in every repository that has none of its own: the [code of conduct](CODE_OF_CONDUCT.md),
[CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), the
[pull request template](.github/pull_request_template.md) and the [issue forms](.github/ISSUE_TEMPLATE). One issue
form in a repository replaces all the forms here.
[profile/README.md](profile/README.md) is the page of the organization.

GitHub doesn't pass on licenses, workflows, `dependabot.yml` or settings.

## Settings

`scripts/settings` shows how the settings on GitHub differ from the ones it has, and changes them with `--apply`.
[settings.toml](settings.toml) lists the repositories.

To add a repository:

1. Make it from the [template](https://github.com/hemocyte/template), which has CI, releases and the files that
   GitHub doesn't pass on. For a repository that exists already, copy them from there. It needs a job named
   `CI passed`, which is the only check that `main` requires. Without such a job, no pull request can be merged.
2. Add it to `settings.toml`.
3. Make it public. On GitHub's free plan, private repositories have no rulesets.
4. Run `scripts/settings NAME --apply`.
5. For releases, follow [docs/releasing.md](docs/releasing.md).
6. For pages on [hemocyte.github.io](https://hemocyte.github.io), follow
   [docs/documentation.md](docs/documentation.md).

## Problems with Blood

The [issues with the label `blood`](https://github.com/hemocyte/.github/issues?q=label%3Ablood) are the problems
with Blood that our projects ran into. If one is reported to Blood, `scripts/blood-issues` looks at it every day
and writes the news on our issue.

## Work on this repository

`scripts/check` runs the tests and checks the workflows. It needs Linux on x86-64 and Python 3.11 or newer.

The code is under the [MIT license](LICENSE).
