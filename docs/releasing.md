# Releases

A repository releases with [Birgus](https://github.com/hemocyte/birgus), which `birgus.toml` configures. It reads
the commits on `main` and keeps a pull request open with the next version and the changelog. Merging that makes
the tag and the release. What happens after that, such as building programs, is in the repository itself.

## The GitHub App

Each repository has a private GitHub App of its own, because CI wouldn't start on a pull request from the
workflow's own token. An App per repository means that a mistake in one release workflow can't change another
repository. The App trusts one workflow on one branch, so there's no key to keep.
[GitHub's guide](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/creating-a-workload-federation-policy-for-a-github-app)
has more. This way to log in is a public preview, so it may change.

An owner of the organization sets it up, in this order:

1. Run `scripts/settings NAME --apply`. It makes the environment `release`, which only `main` can use.
2. Make the App in the settings of the organization, under "Developer settings". It has no webhook, can be
   installed "Only on this account", and can read and write contents and pull requests.
3. Install it on this one repository.
4. Under "Credentials" and "Workload federation", add a policy with these values:
   - the repository, the workflow file `.github/workflows/release.yml` and the branch `main`
   - the events `push` and `workflow_dispatch`, and no others
   - the claim `environment_node_id` with the ID of the environment `release`, because the form doesn't offer
     `environment`: `gh api repos/hemocyte/NAME/environments/release --jq .node_id`

   If somebody deletes the environment and makes it again, it gets a new ID, and the policy needs that one.
5. Set the variable `RELEASE_APP_ID` to the App ID: `gh variable set RELEASE_APP_ID --repo hemocyte/NAME --body ID`
6. Run `scripts/settings NAME --apply` again. Now it also lets the App make tags. Without this, the first
   release fails.
7. Set the variable `RELEASE_APP_CLIENT_ID` to the Client ID, which switches the workflow on:
   `gh variable set RELEASE_APP_CLIENT_ID --repo hemocyte/NAME --body ID`
8. Start the workflow for the first time: `gh workflow run release.yml --repo hemocyte/NAME`

The job needs `environment: release` and the permission `id-token: write`. No other job of the workflow should
have both.

In a project with pages on [hemocyte.github.io](https://hemocyte.github.io), the last job of the workflow updates
the site. It uses [another App](documentation.md#the-github-app), which needs a policy for that project too.

## The speed page

A project with a page `speed` measures it again right before each release:

1. Wait until the pull request of the release has everything. Check out its branch `birgus/release`, which has the
   new version already, and build the program the way it's released.
2. Run the command that the project's `docs/releasing.md` names, on a computer that does nothing else. It writes
   the numbers, the version and the date into the page.
3. Put the page on a branch from the newest `main`, and open a pull request such as `docs: measure 0.4.0`.
4. Merge that, run the job `Speed page` of the release again, and merge the release.

If the program changes after that, measure it again. If a fix is urgent, release it first, and measure after it.

This job in `ci.yml` is the reminder. Don't add it to `CI passed`, because it shouldn't stop a release:

```yaml
speed:
  name: Speed page
  if: github.head_ref == 'birgus/release' && github.event.pull_request.head.repo.full_name == github.repository
  runs-on: ubuntu-24.04
  timeout-minutes: 5
  permissions:
    contents: read
  steps:
    - uses: actions/checkout@0123456789abcdef0123456789abcdef01234567 # v7.0.1
      with:
        ref: main # so that a new run sees the newest page
        persist-credentials: false
    - run: |
        version=${TITLE#chore: release }
        if ! grep --quiet --fixed-strings "Mytool $version" docs/site/speed.mdx; then
          echo "::error file=docs/site/speed.mdx::The numbers aren't from $version. docs/releasing.md says how to measure it"
          exit 1
        fi
      env:
        TITLE: ${{ github.event.pull_request.title }}
```

## Blood

`setup-blood` installs the version that `workspace.blood` of a repository names. A newer Blood needs no change
here, unless it changes how it's installed. Then change the commit in
[action.yml](../actions/setup-blood/action.yml) and [install-on-arm](../actions/setup-blood/install-on-arm), and
the checksum in the second.
