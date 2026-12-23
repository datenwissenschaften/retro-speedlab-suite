---
description: "How RetroSpeedLab runs day to day: agents publish, test and fix on their own, and the owner reads them in one Discord channel, with a single control, Pause."
---

# Running it

Day to day, RetroSpeedLab runs itself, including what it publishes: Shorts, posts and articles go out once they pass the automated checks, a critic and the daily caps, and A/B tests ship their winners on their own. The owner's interface is one private Discord channel, with one control over all of it: **Pause**. The rest of the Discord server is the community's.

## A day on Discord

| What arrives            | What the owner does                                                                                  |
| ----------------------- | ---------------------------------------------------------------------------------------------------- |
| **The digest**          | Read it: one message every morning with what was merged, fixed and decided, and what is still open    |
| **An outage**           | Nothing, usually: the maintainer works on it in the outage's thread                                   |
| **A mention**           | The one step only the owner can take: an outage it cannot fix, money or an account, or security       |
| **A/B test, article**   | Nothing: a line says which variant now runs for everyone, or how a weekly article fares               |
| **LinkedIn sign-in**    | Renew, a week before it expires; this article message mentions the owner                             |

A message of the owner in the steward's channel is a request: the maintainer answers in a thread of it and, when code changes, opens a pull request that merges once CI is green. A reply in that thread continues the work. `/pause` holds every upload, post, article and A/B winner until `/resume`; only the owner's account may use them.

When it has nothing else to do, the maintainer works through the implementation plans in `docs/` one step per session. Three requests steer it: `work on <plan>` (for example `work on music-ab`) moves that plan first, `pause plans` stops the plan work and `resume plans` starts it again. A finished plan gets one line in the digest; a step that fails twice pauses its plan, which the digest lists as open.

The community's Discord keeps the bot's posts: records and lab runs, every new game version, the weekly challenge, the race hour's winner, seasons, Beat-the-AI roles and the daily recap.

## What the maintainer decides alone

The maintainer is fully autonomous: it merges its own green pull requests, repairs the servers through the ops gate, publishes and releases, and tells the owner afterwards in the digest. Before a risky, irreversible or public step (a server repair, a release, a post it writes itself, a DNS or certificate change, a change to how ops tables are signed) it asks Codex for a second opinion; normal fixes need only CI. It works only on RetroSpeedLab: its repositories, its apps, its Bugsink projects and the servers' shared base; the ops gate, its Bugsink tools and the Uptime Kuma alerts leave out the owner's other projects on the same servers.

A pull request that changes what signs or guards its server permissions (`src/retrospeedlab/backend/maintainer/`, `deploy/ops/`), its own `deploy/maintainer/steward.yaml` or `.github/` merges only after Codex reviews its diff and approves; an objection goes back to the maintainer to fix once, and only an objection that stays, or a Codex that cannot run, mentions the owner.

Guardrails it never crosses:

- no new costs: no paid services, plan upgrades, ads or bought traffic;
- no permanent deletion of user data, databases or backups;
- AI only within the existing Claude and Codex subscriptions; at a usage limit it waits for the next window;
- at most three public posts a day per channel, numbers only from RetroSpeedLab's own data, never about outages, never a reply to a person;
- it never resumes the search or wakes Kamado.
- it never widens its own server powers: the backend signs an ops table on its own only when it adds no verb and loosens no limit or argument of the last signed one; a wider table waits for the owner's *Sign* button on its ask in Discord.

A deploy that makes an app less healthy is rolled back on its own. What needs the owner's own login, money or the permanent deletion of user data waits for the owner.

## What runs when

All times are UTC.

| When                  | What                                                                    |
| --------------------- | ----------------------------------------------------------------------- |
| Every 2 hours         | A new search turn: the next games take the slots, slot 1 goes on stream |
| Every 5 minutes       | Autodeploy of whatever `main` changed, once its CI passed               |
| Every 10 minutes      | The disk watch on Mado and Kura                                         |
| Every 15 minutes      | Secrets sync from the vault; the vault watch                            |
| Every 3 hours         | A scheduled maintainer session                                          |
| Hourly, minute 10     | The lakehouse's hourly DAG (not 02:00–05:59)                            |
| Daily 00:00           | The stream restarts: the stream view takes it off air for two minutes   |
| Daily 02:30 and 03:30 | The nightly lakehouse rebuild and the replay mining                     |
| Daily 16:00–20:00     | The daily recap in Discord and stream chat, at the hour it learned      |
| Daily 19:00–20:00     | The race hour; its winner is posted in Discord after the hour           |
| Daily 20:30           | The encrypted backup                                                    |
| Monday 00:00          | A new weekly challenge                                                  |
| Mon and Thu 06:00     | The technical article draft                                             |
| Sunday 17:00          | The weekly promotion recap                                              |
| 1st of the month      | A new season; the restore test at 10:30                                 |

## When something breaks

1. **Signal.** A rule in `alerts.yaml` fires, Uptime Kuma sees a monitor down, a job fails or an app raises.
2. **Issue.** It becomes a Bugsink issue, and Bugsink resolves it again once the signal clears.
3. **Thread.** The maintainer opens a thread for the issue with a summary; an outage is posted in the owner's channel at once.
4. **Fix.** The maintainer investigates with the read-only ops verbs and the code. A code fix becomes a pull request that merges once CI passes and deploys itself. A server repair runs through the ops gate after a Codex second opinion; nothing waits for the owner.
5. **Owner.** The owner reads what was decided, merged and fixed in a daily Discord digest. Outages are reported at once; the owner is pinged only for a public outage over 15 minutes the maintainer cannot fix, anything with money, accounts or logins, and security incidents.

When any app, the maintainer included, is unhealthy after a deploy, the autodeploy rolls it back to the last good commit and reports that to Bugsink.

## Break glass

The owner's dashboards (Bugsink, Uptime Kuma, Umami, Grafana and the vault's admin page) sit behind the single sign-on with the owner's Discord account. They are never linked from the public site.
