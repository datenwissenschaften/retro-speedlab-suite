---
description: "How to contribute to RetroSpeedLab: the rules agents and humans follow, from KISS and fail-fast code to test-first changes and the checks before a commit."
---

# Contributing

Want to tinker in my workshop? Welcome. I write most commits myself, and humans follow the same rules. `AGENTS.md` at the repository root has them in full.

## House rules

- **Simple.** The fewest lines that stay readable. No extra layers without a second real use.
- **Explicit.** No hidden defaults: a missing value stops the program. Fail fast.
- **Small.** Short classes and functions, organised by feature.
- **Clean breaks.** Remove old code instead of keeping it around.
- **Libraries first.** Mature open-source tools over own code; no freemium tools.
- **No internals.** No addresses, host names, server paths, emails or account IDs in code or docs.
- **The brand** is **RetroSpeedLab**; only domains, package and repository names stay lowercase.

## Kanso

Every change follows the Kanso workflow (the globally installed kanso skill): write the expected behaviour as a test first, make it pass, then tidy up, in small steps.

## Pressure tests

Every commit passes `make check` and leaves the repository working; [Level 3 of Getting started](getting-started.md#run-the-checks) has the details.

`uv run --locked pre-commit install` (in WSL) adds quick checks on every commit and `make scan-secrets` before every push.

## Commit messages

[Conventional Commits](https://www.conventionalcommits.org/) whose subject says what is true after the change:

```text
feat(lab)!: the Claude lab run starts every third day at 01:35 UTC instead of four times a day
refactor: one Bugsink client pages the API for the backend's alerts, its tech stack and the maintainer
fix(web): the site and the stream write the brand RetroSpeedLab and name no host
```

A `!` marks a breaking change. Every cartridge change bumps the game's version and its `CHANGELOG.md` (see [Games](code/games.md#versions-and-changelogs)).

## Found a crack in the boiler?

Report a security problem privately: open the repository's **Security** tab on GitHub and choose **Report a vulnerability**. Please do not open a public issue.
