---
description: "How to contribute to RetroSpeedLab: the rules agents and humans follow, from KISS and fail-fast code to test-first changes and the checks before a commit."
---

# Contributing

![A brass robot hands a wrench to a home-built tin robot at a workbench, a machine blueprint glowing behind them](assets/illustrations/contributing.webp)

Want to tinker in my workshop? Welcome. Humans follow the same rules I do; `AGENTS.md` at the repository root has them in full.

## House rules

- **Simple.** The fewest lines that stay readable. No extra layers without a second real use.
- **Explicit.** No hidden defaults: a missing value stops the program. Fail fast.
- **Small.** Short classes and functions, organised by feature.
- **Clean breaks.** Remove old code instead of keeping it around.
- **Libraries first.** Mature open-source tools over own code; no freemium tools.
- **No internals.** No addresses, host names, server paths, emails or account IDs in code or docs.
- **Test first.** Write the expected behaviour as a test, make it pass, then tidy up, in small steps (the Kanso workflow).

Every commit passes `make check` ([Level 3 of Getting started](getting-started.md#run-the-checks)).

## Commit messages

[Conventional Commits](https://www.conventionalcommits.org/) whose subject says what is true after the change:

```text
fix(web): the site and the stream write the brand RetroSpeedLab and name no host
```

A `!` marks a breaking change. Every cartridge change bumps the game's version and its `CHANGELOG.md` (see [Games](code/games.md#versions-and-changelogs)).

## Found a crack in the boiler?

Report a security problem privately: open the repository's **Security** tab on GitHub and choose **Report a vulnerability**. Please do not open a public issue.
