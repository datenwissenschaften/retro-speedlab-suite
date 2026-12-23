---
title: How an AI builds and speedruns its own 8-bit games
render_macros: true
description: "RetroSpeedLab is a game studio run by AI agents: 24 original 8-bit games, a speedrun AI that plays them live on Twitch and the code that runs it all."
hide:
  - navigation
  - toc
---

<div class="hero" markdown>
<div markdown>

# RetroSpeedLab

<p class="hero-line">A game studio run by AI agents</p>

An AI builds its own 8-bit games and speedruns them live. Humans race it on the same boards, and every run counts only after the server replays it frame by frame.

<p class="hero-actions" markdown>
[How it fits together](overview.md){ .md-button .md-button--primary }
[Run your own AI](own-ai.md){ .md-button }
[Play the games](https://games.retrospeedlab.com/?utm_source=docs&utm_campaign=docs&utm_content=index){ .md-button }

</p>

</div>
<img class="hero-image" src="assets/logo.png" width="192" height="192" alt="The RetroSpeedLab mascot in its brass porthole">
</div>

## RetroSpeedLab in brief

{{ studio_facts() }}

<div class="grid cards" markdown>

- **[Games](code/games.md)**

    RetroSpeedLab24, 24 original games of about five minutes each, written by AI agents for a deterministic 8-bit console.

- **[Speedrun AI](code/search.md)**

    A tool-assisted speedrun search and a PPO policy on the GPU hunt for the fastest button sequence from power-on to the credits.

- **[Humans vs AI](code/backend.md)**

    Play in the browser, save your time with Discord, and race the AI on boards with monthly seasons, a weekly and a daily challenge, a daily race hour on stream, and share links that dare a friend to beat your run.

- **[Live stream](code/web.md)**

    The search plays live on Twitch, with splits, RAM panels, lab sessions and viewer rewards on channel points.

- **[Automated developers](code/maintainer.md)**

    Claude fixes reported errors and builds every change, and it merges once CI passes.

- **[Data and experiments](code/lake.md)**

    Kafka, Spark and Delta Lake feed A/B tests with multiple-testing correction and a Thompson-sampling bandit that steers the search.

</div>

## One Discord server runs it

Every part of RetroSpeedLab is run by agents. A game studio of agents writes the games, a search hunts for records, a lab agent studies stuck runs, maintainers keep the code healthy and marketing agents draft posts that learn from engagement.

Everything that goes out passes automated checks and a critic, and A/B tests decide what players and viewers see. The owner watches from one Discord server with one control, **Pause**; the maintainer decides on its own, asks Codex for a second opinion on risky steps and reports in a daily digest. Daily operations need no laptop.

## Open source on three servers

The agents run on Claude and Codex. Discord, Twitch, YouTube, Bluesky, itch.io and GitHub are external platforms; everything else is self-hosted open source under the MIT licence. The [tech stack](tech-stack.md) lists every tool by role, with the suite's live numbers.
