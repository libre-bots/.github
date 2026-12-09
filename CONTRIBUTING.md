# Contributing to Libre Bots

Thanks for helping. This guide is for every Libre Bots repository that has no contributing guide of its own.

## Pull requests

- Each repository's README says how to set it up and run its checks. Most use [mise](https://mise.jdx.dev): run
  `mise install`, then `make lint` and `make test` before you push.
- Keep a pull request to one change, and add tests for the behaviour you change.
- Title the pull request with a plain imperative sentence in sentence case, such as "Add tiers to the starboard": no
  prefix like `feat:`, no issue number and no full stop. In the description, say in two or three sentences what
  changes and why.
- CI has to pass; its `CI Done` check sums up the other jobs. CodeRabbit reviews every pull request, so answer its
  comments or resolve them.
- Add a changelog fragment, as described below.

## Changelog fragments

Every pull request adds a fragment, `changes/<pull request number>.<type>.md`. Open the pull request first to get its
number, then push the fragment. A pull request that does two kinds of change, such as a feature that also breaks
something, adds one fragment of each type. Renovate's pull requests and the release pull requests need none.

### Types

Pick the first type that fits:

- `breaking`: users have to change something on their side, such as a removed or renamed command, setting,
  environment variable, workflow input or API.
- `deprecation`: something still works but will go away; name what replaces it.
- `feature`: something new users can do or see.
- `optimization`: the same result, faster or with fewer resources.
- `bugfix`: something that did not work as intended now does.
- `documentation`: READMEs, guides, docstrings and help texts.
- `internal`: nothing users notice, such as tests, CI, refactoring or tooling. It is checked but never listed in the
  changelog.

### Writing a fragment

- Write one short line in the imperative, like a commit subject: "Add …", "Fix …", "Remove …". For something that
  changed, "`name` is now …" works too.
- Give the most important facts of what was done or changed. Add a reason only when it is not obvious, as a short
  clause ("as …", "so …", "which …").
- Leave out the full stop at the end.
- For several related changes, write a short head line ending in a colon, then a `- ` list.
- Put identifiers, commands, settings, environment variables and workflow inputs in backticks.
- No link (towncrier adds the one to the pull request), no "this PR" and no emoji.

### Examples

Good:

| Repository | Type | Fragment |
|---|---|---|
| starboard | `feature` | ``Add tiers that change a post's emoji and colour`` |
| kit | `feature` | ``Add the `APPLY_PROFILE` setting so the set-up step can leave the bot's avatar and banner as they are`` |
| kit | `feature` | ``Show, export and delete a person's or a server's data with `/privacy` `` |
| hub | `bugfix` | ``Keep a starboard post until the bot confirms deleting it`` |
| hub | `documentation` | ``Explain the code layout in the README`` |
| .github | `breaking` | ``Remove the `bump`, `prerelease` and `scheme` inputs of `release-prepare.yml`, as `release-pull-request.yml` takes them now`` |
| .github | `internal` | ``Check out only the scripts of the shared repository`` |

Several related changes in one fragment, `feature` in starboard:

```markdown
Add the post page to the settings panel:
- Choose between copies and Discord forwards
- Name the author by nickname, display name or username
```

Bad:

| Fragment | What is wrong |
|---|---|
| ``This PR adds tiers to the starboard.`` | "This PR", not imperative, and a full stop at the end. |
| ``Fixed a bug.`` | Says nothing about what was broken; past tense and a full stop. |
| ``Added the APPLY_PROFILE setting (#15)`` | Past tense, no backticks around the setting, and the pull request number, which towncrier adds. |
| ``:tada: New /privacy command!`` | An emoji, no verb, and `/privacy` is not in backticks. |
| ``There was a problem with the presence while the gateway was disconnected, which is now fixed.`` | Vague and not imperative; write "Keep the presence quiet while the gateway is disconnected". |
| ``Give every hub call its own file`` as a `feature` | Users notice nothing, so the type is `internal`. |

The changelog is built from the fragments when a release pull request is opened; `CHANGELOG.md` is edited by hand
only to fix a typo in a release pull request before it is merged.
