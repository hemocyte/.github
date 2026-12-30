# Contributing

This is for the repositories of Hemocyte that have no `CONTRIBUTING.md` of their own.

- For a mistake, open an issue with what you did, what happened and what you expected.
- For a larger change, open an issue first, so that nobody does work that doesn't fit.
- Report a security problem [in private](SECURITY.md).
- The [code of conduct](CODE_OF_CONDUCT.md) counts everywhere here.

## Pull requests

1. Run the checks of the repository, which are in `scripts/`. Add a test for what you change.
2. Open a pull request. Its title becomes the commit message, so it has to be a
   [conventional commit](https://www.conventionalcommits.org): `fix: ...`, `feat: ...`, `perf: ...`,
   `docs: ...`, `test: ...`, `refactor: ...`, `build: ...`, `ci: ...`, `chore: ...`, `style: ...` or
   `revert: ...`. A `!` before the colon marks a breaking change.
3. If you aren't a collaborator, CI waits for a maintainer to approve the run.

You can have three pull requests open at a time in all repositories together. After your first one is merged,
there's no limit in that repository.
