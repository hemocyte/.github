# Instructions for agents

Read [README.md](README.md) first.

## What you may do on GitHub

You may push branches and open pull requests. Only the maintainer does these, also when your login could:

- approve workflow runs of outside contributors
- merge pull requests, and turn on auto-merge
- make tags and releases, and merge the pull request of a release
- change settings, which includes `scripts/settings --apply`. Without `--apply` it only reads, so that's fine.

Never push to `main`.

## Rules

- Every repository of Hemocyte runs the actions here. Keep them small, and don't add an action of someone else
  without asking.
- Give actions as a full commit with the version in a comment. Use `$/` for the ones in this repository.
- Pass titles, branch names and other outside text to shell commands in environment variables.
- A changed input, output or needed permission of an action breaks the others, so its title gets a `!`.
- Never write a private email address or a secret in a file. This repository is public.
- Run `scripts/check` before you open a pull request, and give it a title that's a conventional commit.
