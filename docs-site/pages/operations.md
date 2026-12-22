---
description: "How RetroSpeedLab runs day to day: agents publish, test and fix on their own, and the owner steers from one console with a single control, Pause."
---

# Running it

Day to day, RetroSpeedLab runs itself, including what it publishes: Shorts, posts and articles go out once they pass the automated checks, a critic and the daily caps, and A/B tests ship their winners on their own. The owner's interface is the steward's console at `steward.retrospeedlab.com`, an installable web app on the phone, with one control over all of it: **Pause**. Discord is the community's place; it asks the owner nothing.

## A day in the console

| What arrives             | What the owner does                                                                                       |
| ------------------------ | --------------------------------------------------------------------------------------------------------- |
| **Alert card**           | Nothing, usually: the maintainer picks it up in the card's thread and reports back                        |
| **Needs the owner**      | Do the one step on its first line, then press Done — check again                                          |
| **Pull request**         | Nothing: built by Claude, merged once CI is green                                                         |
| **Ops approval**         | Approve or Deny a proposed server action on the backend's decision page; an approval runs once within 14 minutes |
| **Enable verbs**         | Approve a new ops-gate verb table on the backend's decision page before the servers install it            |
| **Autonomous publishing**| Pause holds every upload, post, article and A/B winner until Resume                                       |
| **Article card**         | Nothing: it follows the draft until it is published, one a week                                           |
| **LinkedIn sign-in**     | Renew, a week before the LinkedIn sign-in expires                                                         |
| **A/B test**             | Nothing: it says which variant now runs for everyone; Seen clears it                                      |

The console signs the owner in with Discord and lets no other account in. A push reaches the phone when a request is answered, an approval waits or something fails. Approve, Deny and Enable open the backend's own decision page, which signs the owner in with Discord again before it signs anything, so the steward never holds the approver's key.

A request in the console's form, or a reply in a thread, is a request: the maintainer turns it into a session and, when code changes, a reviewed pull request. Three shortcuts under the New request box answer the frequent questions in one tap: *Yesterday's numbers* and *Running A/B tests* show the backend's numbers as cards, and *New A/B test* asks for what to test, the two variants and the goal, and sends that as a request.

Every maintainer text is short: the first line is the state or the one thing the owner must do, followed by at most three bullets, at most 300 characters. On a card that needs the owner, **✅ Done — check again** sends the maintainer to re-run what failed: the card shows Checking… and then the result, ✅ when it holds or the one step still missing. A ✅ on a code issue resolves it in Bugsink and closes the card; ops alerts still close when their signal clears.

When it has nothing else to do, the maintainer works through the implementation plans in `docs/` one step per session. Three requests steer it: `work on <plan>` (for example `work on music-ab`) moves that plan first, `pause plans` stops the plan work and `resume plans` starts it again. A finished plan gets one line in the console; a step that fails twice pauses its plan and opens a thread.

The community's Discord keeps the bot's posts: records and lab runs, every new game version, the weekly challenge, seasons, Beat-the-AI roles and the daily recap.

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
| Daily 20:30           | The encrypted backup                                                    |
| Monday 00:00          | A new weekly challenge                                                  |
| Mon and Thu 06:00     | The technical article draft                                             |
| Sunday 17:00          | The weekly promotion recap                                              |
| 1st of the month      | A new season; the restore test at 10:30                                 |

## When something breaks

1. **Signal.** A rule in `alerts.yaml` fires, Uptime Kuma sees a monitor down, a job fails or an app raises.
2. **Issue.** It becomes a Bugsink issue, and Bugsink resolves it again once the signal clears.
3. **Card.** The maintainer shows the issue as a card in its console with a summary and a thread.
4. **Fix.** The maintainer investigates with the read-only ops verbs and the code. A code fix becomes a pull request that merges once CI passes and deploys itself. A server repair runs through the ops gate after a Codex second opinion; nothing waits for the owner.
5. **Owner.** The owner reads what was decided, merged and fixed in a daily Discord digest. Outages are reported at once; the owner is pinged only for a public outage over 15 minutes the maintainer cannot fix, anything with money, accounts or logins, and security incidents.

When any app, the maintainer included, is unhealthy after a deploy, the autodeploy rolls it back to the last good commit and reports that to Bugsink.

## Break glass

The owner's dashboards (Bugsink, Uptime Kuma, Umami, Grafana and the vault's admin page) sit behind the single sign-on with the owner's Discord account. They are never linked from the public site.
