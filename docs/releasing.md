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

## Blood

`setup-blood` installs the version that `workspace.blood` of a repository names. A newer Blood needs no change
here, unless it changes how it's installed. Then change the commit in
[action.yml](../actions/setup-blood/action.yml) and [install-on-arm](../actions/setup-blood/install-on-arm), and
the checksum in the second.
