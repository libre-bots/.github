# Libre Bots shared files

This repository holds what every Libre Bots repository shares: the front page of the organization, the brand files,
and the CI, release and Renovate set-up.

## What lives where

| Path | What it is |
|---|---|
| `profile/README.md` | The front page of the organization on GitHub. |
| `brand/` | Logos, banners, the animated icons and the emojis of the bots' panels, one folder per bot. See [brand/README.md](brand/README.md). |
| `.github/workflows/changelog-check.yml` | Reusable workflow for CI: fails a pull request that adds no valid changelog fragment. |
| `.github/workflows/release-pull-request.yml` | Reusable workflow: works out the next version, writes its section of `CHANGELOG.md` and opens the release pull request. |
| `.github/workflows/release-prepare.yml` | Reusable workflow: after a release pull request is merged, reads the version from `CHANGELOG.md`, builds the Python packages and container images, and creates the tag. |
| `.github/workflows/release-finish.yml` | Reusable workflow: tags the images, writes the GitHub release from `CHANGELOG.md`, and checks that what was published installs and runs. |
| `.github/workflows/release-announce.yml` | Reusable workflow: announces a release on Discord. |
| `actions/ci-done/` | Action for the last job of a CI workflow. It passes only when every job in its `needs` succeeded or was skipped. |
| `renovate/default.json` | The Renovate preset of every repository. |
| `scripts/` | The version, changelog, fragment and announcement helpers the workflows run, the helper that writes the test logos and the GIF packer for the animated icons, with their tests. |

## Using the shared parts

Workflows and the action are pinned to a commit, with the version as a comment.

The last job of a CI workflow. It is named `CI Done`, because a release only starts on a commit whose `CI Done` check
is green, and its `needs` lists every other job:

```yaml
ci-done:
  name: CI Done
  if: ${{ always() }}
  needs: [lint, test]
  runs-on: ubuntu-latest
  permissions: {}
  steps:
    - uses: libre-bots/.github/actions/ci-done@<commit> # vX.Y.Z
      with:
        needs: ${{ toJSON(needs) }}
```

The CI workflow also calls the fragment check and lists it in `CI Done`'s `needs`:

```yaml
changelog:
  permissions:
    contents: read
  uses: libre-bots/.github/.github/workflows/changelog-check.yml@<commit> # vX.Y.Z
```

A release workflow runs on `workflow_dispatch` and on a push to `main` that changes `CHANGELOG.md`. On the dispatch it
calls `release-pull-request.yml`; on the push it calls `release-prepare.yml`, then `release-finish.yml` and
`release-announce.yml` when `release-prepare.yml` outputs `release` as `true`. The inputs are described in the workflow
files, and [this repository's release workflow](.github/workflows/release.yml) is a complete example without packages,
images or an announcement.

## Releasing a repository

**Fragments.** Every pull request adds one file to `changes/`, named `<pull request number>.<type>.md`, with one or
two sentences for users. The types are `feature` (listed under "New"), `fix` ("Fixed"), `breaking` ("Breaking
changes", listed first) and `internal` (checked, never listed). The fragment check fails a pull request without one,
except Renovate's and the release pull requests. Renovate's updates are counted instead, in a line at the end of
each release's section.

**The release button.** Run the workflow "release" from the repository's Actions tab on `main`, pick `patch`, `minor`
or `major`, and tick the box for a release candidate. It opens the pull request "Release <version>" from the branch
`release/v<version>`: towncrier writes the version's section at the top of `CHANGELOG.md` and deletes the fragments
(a release candidate keeps them, and the final release drops the candidates' sections). Running it again for the same
version updates that pull request. Merging it releases the version: the tag, the packages and images, the GitHub
release with the section as its notes and, except for a release candidate, the announcement on Discord.

**The configuration.** `towncrier.toml` in the repository root, with the repository's name in the link:

```toml
[tool.towncrier]
directory = "changes"
filename = "CHANGELOG.md"
start_string = "<!-- towncrier release notes start -->\n"
title_format = "## {version} ({project_date})"
issue_format = "[#{issue}](https://github.com/libre-bots/<repository>/pull/{issue})"

# Fragments of the type internal are checked but never listed; the release pull request deletes them.

[[tool.towncrier.type]]
directory = "breaking"
name = "Breaking changes"
showcontent = true

[[tool.towncrier.type]]
directory = "feature"
name = "New"
showcontent = true

[[tool.towncrier.type]]
directory = "fix"
name = "Fixed"
showcontent = true
```

and a `CHANGELOG.md` that starts with:

```markdown
# Changelog

<!-- towncrier release notes start -->
```

To see the next section before releasing, run `uvx towncrier build --draft --version next`.

**The app and the secrets.** The release pull request is pushed and opened by a GitHub App, so CI and review run on
it, which they would not for a pull request opened with `GITHUB_TOKEN`. The app needs the repository permissions
contents and pull requests (read and write) and is installed on every repository that releases. The organization
holds these, visible to every repository that releases:

| Name | Kind | What it is |
|---|---|---|
| `RELEASE_APP_CLIENT_ID` | Variable | The client ID of the app. |
| `RELEASE_APP_KEY` | Secret | A private key of the app. |
| `DISCORD_RELEASES_WEBHOOK` | Secret | The URL of the Discord webhook that announces releases. |

Renovate, in a repository's `renovate.json`:

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["github>libre-bots/.github//renovate/default"]
}
```

## Versions

The tags of this repository version the workflows and the action. Renovate reads the preset from `main` and the
brand files are linked from `main`, so a change to either applies as soon as it is merged.
