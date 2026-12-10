# Libre Bots shared files

This repository holds what every Libre Bots repository shares: the front page of the organization, the brand files,
and the CI, release and Renovate set-up.

## What lives where

| Path | What it is |
|---|---|
| `profile/README.md` | The front page of the organization on GitHub. |
| `CONTRIBUTING.md` | How to open a pull request and write its changelog fragment, shown by GitHub for every repository of the organization that has no guide of its own. |
| `brand/` | Logos, banners, the animated icons and the emojis of the bots' panels, one folder per bot. See [brand/README.md](brand/README.md). |
| `.github/workflows/changelog-check.yml` | Reusable workflow for CI: fails a pull request that adds no valid changelog fragment. |
| `.github/workflows/release-pull-request.yml` | Reusable workflow: works out the next version, writes its section of `CHANGELOG.md` and opens the release pull request. |
| `.github/workflows/release-prepare.yml` | Reusable workflow: after a release pull request is merged, reads the version from `CHANGELOG.md`, builds the Python packages and container images, and creates the tag. |
| `.github/workflows/release-finish.yml` | Reusable workflow: tags the images, writes the GitHub release from `CHANGELOG.md`, and checks that what was published installs and runs. |
| `.github/workflows/release-announce.yml` | Reusable workflow: announces a release on Discord. |
| `actions/ci-done/` | Action for the last job of a CI workflow. It passes only when every job in its `needs` succeeded or was skipped. |
| `renovate/default.json` | The Renovate preset of every repository. |
| `scripts/` | The version, changelog, fragment and announcement helpers the workflows run, the changelog template, the helper that writes the test logos and the GIF packer for the animated icons, with their tests. |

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
images or an announcement. Its concurrency keeps the two apart: pushes queue behind each other and are never replaced,
and a dispatch never cancels a release.

Renovate, in a repository's `renovate.json`:

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["github>libre-bots/.github//renovate/default"]
}
```

## Releasing a repository

**Fragments.** Every pull request adds one file to `changes/`, named `<pull request number>.<type>.md`, with one
short line written as [CONTRIBUTING.md](CONTRIBUTING.md#changelog-fragments) describes. The types, in the order the
changelog lists them: `breaking` (under "Breaking Changes"), `deprecation` ("Deprecation"), `feature` ("Features"),
`optimization` ("Optimizations"), `bugfix` ("Bugfixes") and `documentation` ("Documentation Improvements"), and
`internal`, which is checked but never listed. The fragment check fails a pull request without one, except Renovate's
and the release pull requests. Renovate's updates are counted instead, in a line at the end of each release's
section.

**The release button.** Run the workflow "release" from the repository's Actions tab on `main`, pick `patch`, `minor`
or `major`, and tick the box for a release candidate. It opens the pull request "Release <version>" from the branch
`release/v<version>`: towncrier writes the version's section at the top of `CHANGELOG.md` and deletes the fragments
(a release candidate keeps them, and the final release drops the candidates' sections). Running it again for the same
version closes that pull request and opens a new one; a run whose commit is no longer the tip of `main` stops, so start
a new one. Run it again whenever `main` moves while the pull request is open: a final release whose section leaves out
a fragment or a dependency update merged in between is refused after the merge. Merging it releases the version: the
tag, the packages and images, the GitHub release with the section as its notes and, except for a release candidate, the
announcement on Discord. A version is only proposed and only released when it is newer than every tag, release
candidates included. While the newest section of `CHANGELOG.md` has no tag, the button refuses to start; re-run that
release, or revert its pull request and press the button again.

**The configuration.** `towncrier.toml` in the repository root, with the repository's name in the link:

```toml
[tool.towncrier]
directory = "changes"
filename = "CHANGELOG.md"
start_string = "<!-- towncrier release notes start -->\n"
title_format = "## {version} ({project_date})"
issue_format = "[#{issue}](https://github.com/libre-bots/<repository>/pull/{issue})"
# Fragments of the type internal are checked but never listed; the release pull request deletes them.
type = [
    { name = "Breaking Changes", directory = "breaking", showcontent = true },
    { name = "Deprecation", directory = "deprecation", showcontent = true },
    { name = "Features", directory = "feature", showcontent = true },
    { name = "Optimizations", directory = "optimization", showcontent = true },
    { name = "Bugfixes", directory = "bugfix", showcontent = true },
    { name = "Documentation Improvements", directory = "documentation", showcontent = true },
]
```

and a `CHANGELOG.md` that starts with:

```markdown
# Changelog

<!-- towncrier release notes start -->
```

`towncrier.toml` names no template, and the release pull request refuses one that does: it writes the section with
[`scripts/changelog-template.md`](scripts/changelog-template.md) from the commit its workflow is pinned to, so every
repository gets the same format without a copy of the template. A section looks like this, with a `---` line before
the next version:

```markdown
## 1.3.0 (2026-12-09)

### Features

- Add tiers that change a post's emoji and colour ([#12](https://github.com/libre-bots/starboard/pull/12))
- Add the post page to the settings panel:
  - Choose between copies and Discord forwards
  - Name the author by nickname, display name or username ([#9](https://github.com/libre-bots/starboard/pull/9))

### Bugfixes

- Keep a post's colour when its board is renamed ([#14](https://github.com/libre-bots/starboard/pull/14))

2 dependency updates.

---
## 1.2.0 (2026-11-20)
```

To see the next section before releasing, run `uvx towncrier build --draft --version next`. It uses towncrier's own
template, which leaves out the `---` line and puts the link of a fragment with a list on a line of its own.

**The app and the secrets.** The release pull request is pushed and opened by a GitHub App, so CI and review run on
it, which they would not for a pull request opened with `GITHUB_TOKEN`. The app needs the repository permissions
contents and pull requests (read and write) and is installed on every repository that releases. The organization
holds these, visible to every repository that releases:

| Name | Kind | What it is |
|---|---|---|
| `RELEASE_APP_CLIENT_ID` | Variable | The client ID of the app. |
| `RELEASE_APP_KEY` | Secret | A private key of the app. |
| `DISCORD_RELEASES_WEBHOOK` | Secret | The URL of the Discord webhook that announces releases. |

### Moving a repository to the release pull request

A repository's release workflow fails once its pins pass v0.2.0 and it has not moved yet, so Renovate leaves that
update for approval in the repository's Dependency Dashboard instead of merging it. Raise the pins by hand in the pull
request that moves a repository, and in that pull request:

1. Add `towncrier.toml` and `CHANGELOG.md` as above, add the fragment check to CI and to `CI Done`'s `needs`, and
   delete `.github/release.yml`: the release notes come from `CHANGELOG.md`, no longer from GitHub's generated notes.
   Add a fragment for each pull request merged since the last release, or the first release lists none of them; the
   fragment check only warns about fragments that name another pull request.
2. In `release.yml`, the dispatch calls `release-pull-request.yml` with `bump` and `prerelease` (and `scheme` for
   calver), and `release-prepare.yml` runs on the push to `main` instead. It no longer takes `bump`, `prerelease` or
   `scheme` and no longer outputs `previous-tag`.
3. The PyPI job stays where it is. It and `finish` only run when `needs.prepare.outputs.release == 'true'`; `finish`
   no longer takes `previous-tag` and takes `notes: ${{ needs.prepare.outputs.notes }}`.
4. The workflow's concurrency is one group per event with `queue: max`. actionlint 1.7.12 does not know `queue` yet;
   a repository that runs actionlint ignores that message the way [this repository](.github/actionlint.yaml) does.

The complete `release.yml` of a repository with a Python package (the hub adds its `images` input to `prepare`):

```yaml
name: release

on:
  workflow_dispatch:
    inputs:
      bump:
        description: Version bump.
        type: choice
        options: [patch, minor, major]
        default: patch
      prerelease:
        description: Create a release candidate.
        type: boolean
        default: false
  push:
    branches: [main]
    paths: [CHANGELOG.md]

concurrency:
  group: release-${{ github.event_name }}
  queue: max

permissions: {}

jobs:
  pull-request:
    if: ${{ github.event_name == 'workflow_dispatch' }}
    permissions:
      contents: read
    uses: libre-bots/.github/.github/workflows/release-pull-request.yml@<commit> # vX.Y.Z
    with:
      bump: ${{ inputs.bump }}
      prerelease: ${{ inputs.prerelease }}
      app-client-id: ${{ vars.RELEASE_APP_CLIENT_ID }}
    secrets:
      app-key: ${{ secrets.RELEASE_APP_KEY }}

  prepare:
    if: ${{ github.event_name == 'push' }}
    permissions:
      contents: write
      checks: read
      packages: write
    uses: libre-bots/.github/.github/workflows/release-prepare.yml@<commit> # vX.Y.Z
    with:
      python-projects: .:librebots.kit

  pypi:
    needs: prepare
    if: ${{ needs.prepare.outputs.release == 'true' }}
    runs-on: ubuntu-latest
    environment: release
    permissions:
      id-token: write
    steps:
      - name: Download the distributions
        uses: actions/download-artifact@<commit> # vX.Y.Z
        with:
          name: python-dist
          path: dist

      - name: Publish to PyPI
        uses: pypa/gh-action-pypi-publish@<commit> # vX.Y.Z
        with:
          skip-existing: true

  finish:
    needs: [prepare, pypi]
    if: ${{ needs.prepare.outputs.release == 'true' }}
    permissions:
      contents: write
      packages: write
      id-token: write
      attestations: write
    uses: libre-bots/.github/.github/workflows/release-finish.yml@<commit> # vX.Y.Z
    with:
      tag: ${{ needs.prepare.outputs.tag }}
      version: ${{ needs.prepare.outputs.version }}
      python-version: ${{ needs.prepare.outputs.python-version }}
      prerelease: ${{ needs.prepare.outputs.prerelease }}
      images: ${{ needs.prepare.outputs.images }}
      python-distributions: librebots-kit
      notes: ${{ needs.prepare.outputs.notes }}

  announce:
    needs: [prepare, finish]
    permissions: {}
    uses: libre-bots/.github/.github/workflows/release-announce.yml@<commit> # vX.Y.Z
    with:
      name: librebots-kit
      colour: "#F1EFE8"
      version: ${{ needs.prepare.outputs.version }}
      notes: ${{ needs.prepare.outputs.notes }}
    secrets:
      discord-webhook: ${{ secrets.DISCORD_RELEASES_WEBHOOK }}
```

## Checks

The tools come from `mise.toml` (`mise install`). Before you push, run what CI runs:

```sh
mise exec -- actionlint
mise exec -- zizmor .github/workflows actions
mise exec -- uv run --python 3.12 --with pytest==9.2.0 --with pillow==13.0.0 --with numpy==2.5.5 pytest scripts
```

## Versions

The tags of this repository version the workflows and the action. Renovate reads the preset from `main` and the
brand files are linked from `main`, so a change to either applies as soon as it is merged.
