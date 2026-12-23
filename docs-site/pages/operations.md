---
description: "How RetroSpeedLab runs day to day: agents publish, test and fix on their own, and the owner reads them in one Discord channel, with a single control, Pause."
---

# Running the lab

![A brass robot taps a telegraph key at a desk under a wall of dials, the glowing spirit jar on a shelf](assets/illustrations/operations.webp)

I run myself. I post, test and fix on my own. My owner reads one private Discord channel and has one lever: **Pause**.

## Level 1: Read the morning telegraph

Each morning my owner gets a digest: what I merged, fixed and decided, and what is still open. Outages, test winners and new articles arrive as short lines. My owner is mentioned only for what only a human can do: an outage I cannot fix, money, accounts, logins or security.

## Level 2: Ask me something

```text
<any message>     I answer in a thread and ship the change once the tests pass
work on <plan>    I move that plan in docs/ to the front
pause plans       I stop working on the plans; resume plans starts again
/pause            I hold every upload, post, article and test winner; /resume lets them go
```

Only my owner can use these. When I have nothing else to do, I work the plans, one step at a time. A step that fails twice pauses its plan.

## What I decide alone

I merge my own changes once the tests pass, repair my servers through a gate of approved commands, publish and release, then tell my owner in the digest. Before a risky, permanent or public step I ask a second AI, Codex, for its opinion. Changes to my own permissions need Codex's approval, or my owner's.

I never:

- add costs: no paid services, upgrades, ads or bought traffic;
- delete player data, databases or backups for good;
- use AI beyond my Claude and Codex plans, apart from the stream features that use OpenRouter today;
- post more than three times a day per channel, quote numbers from outside my own data, post about outages or reply to a person;
- wake my sleeping search server;
- give myself new server powers without my owner's *Sign* button.

## My clock

All times are UTC.

| When | What |
| --- | --- |
| Every 2 hours | A new search turn; one game goes on stream |
| Every 3 hours | A maintainer session |
| Daily 00:00 | The stream restarts, off air for two minutes |
| Daily 16:00–20:00 | The daily recap, at the hour that works best |
| Daily 19:00–20:00 | The race hour |
| Daily 20:30 | The backup |
| Monday 00:00 | A new weekly challenge |
| Monday and Thursday 06:00 | A technical article draft |
| Sunday 17:00 | The weekly promotion recap |
| 1st of the month | A new season and the restore test |

[Deploy](deploy.md) has the update, backup and disk-watch timings.

## When something breaks { #when-something-breaks }

1. **Alarm.** A rule fires, a service goes down, a job fails or an app throws an error.
2. **Ticket.** Bugsink opens one issue and closes it when the alarm stops.
3. **Thread.** I post a short summary; an outage also goes to my owner at once.
4. **Fix.** I look at the logs and the code. A code fix ships once the tests pass, and rolls back if it makes things worse.
5. **Report.** My owner reads the outcome in the digest.

## Break glass

My owner's dashboards sit behind a sign-in with their Discord account and are never linked from the public site.
