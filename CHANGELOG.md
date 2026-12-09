# Changelog

<!-- towncrier release notes start -->

## 0.3.0 (2026-12-09)

### Breaking Changes

- Start releases from a release pull request that the changelog fragments in `changes/` fill, and announce them on Discord:
  - `release-prepare.yml` no longer takes `bump`, `prerelease` or `scheme` and no longer outputs `previous-tag`
  - `release-finish.yml` no longer takes `previous-tag` but needs `notes`
  - [Moving a repository to the release pull request](https://github.com/libre-bots/.github#moving-a-repository-to-the-release-pull-request) lists the steps ([#32](https://github.com/libre-bots/.github/pull/32))

7 dependency updates.

---
