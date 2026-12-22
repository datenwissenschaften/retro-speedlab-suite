---
description: "How RetroSpeedLab fits together: the 8-bit engine, 24 games, the GPU speedrun search, the backend, the website, the stream and the data lake."
---

# How it fits together

RetroSpeedLab is one repository and one product. A deterministic 8-bit console runs 24 original games; a search on the GPU hunts for the fastest run of each; a verified run becomes a movie that the backend stores, the website shows and the stream plays. Everything that happens is an event in the data platform, and automated developers keep the whole system healthy.

<figure class="flow">
  <svg viewBox="0 0 770 400" role="img" aria-labelledby="flow-title">
    <title id="flow-title">Data flow from the engine to the site, the stream and the lake</title>
    <defs>
      <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
        <path d="M0,0 L10,5 L0,10 z" />
      </marker>
    </defs>
    <g class="box"><rect x="20" y="30" width="150" height="60" rx="10" /><text x="95" y="56">Engine</text><text x="95" y="76" class="small">8-bit console</text></g>
    <g class="box"><rect x="20" y="130" width="150" height="60" rx="10" /><text x="95" y="156">Games</text><text x="95" y="176" class="small">24 cartridges</text></g>
    <g class="box accent"><rect x="230" y="80" width="170" height="60" rx="10" /><text x="315" y="106">Search + PPO</text><text x="315" y="126" class="small">runner, Kamado</text></g>
    <g class="box"><rect x="450" y="80" width="140" height="60" rx="10" /><text x="520" y="106">Verified movie</text><text x="520" y="126" class="small">replays from power-on</text></g>
    <g class="box accent"><rect x="450" y="200" width="140" height="60" rx="10" /><text x="520" y="226">Backend</text><text x="520" y="246" class="small">API, boards, bots</text></g>
    <g class="box"><rect x="640" y="140" width="110" height="50" rx="10" /><text x="695" y="170">Site</text></g>
    <g class="box"><rect x="640" y="210" width="110" height="50" rx="10" /><text x="695" y="240">Stream</text></g>
    <g class="box"><rect x="640" y="280" width="110" height="50" rx="10" /><text x="695" y="310">Discord</text></g>
    <g class="box"><rect x="230" y="300" width="170" height="60" rx="10" /><text x="315" y="326">Lake</text><text x="315" y="346" class="small">Kafka, Spark, Delta</text></g>
    <g class="box"><rect x="450" y="320" width="140" height="50" rx="10" /><text x="520" y="350">Bugsink</text></g>
    <g class="box"><rect x="20" y="300" width="150" height="60" rx="10" /><text x="95" y="326">Maintainer</text><text x="95" y="346" class="small">Claude + CI</text></g>
    <g class="line">
      <path d="M170,60 L228,100" />
      <path d="M170,160 L228,120" />
      <path d="M400,110 H448" />
      <path d="M520,140 V198" />
      <path d="M590,220 L638,166" />
      <path d="M590,235 H638" />
      <path d="M590,250 L638,300" />
      <path d="M315,140 V298" />
      <path d="M450,245 L402,315" />
      <path d="M520,260 V318" />
      <path d="M590,345 L638,316" />
      <path d="M695,330 C695,392 95,396 95,363" />
      <path d="M95,300 V193" />
    </g>
  </svg>
</figure>

## The parts

| Part                           | Folder                         | What it does                                                                       |
| ------------------------------ | ------------------------------ | ---------------------------------------------------------------------------------- |
| [Engine](code/engine.md)         | `src/retrospeedlab/engine`     | The console: cartridge contract, sandbox, movies, verifier, videos, browser builds |
| [Games](code/games.md)           | `src/retrospeedlab/games`      | RetroSpeedLab24: 24 cartridges, their speedrun wrappers and scripted routes        |
| [Arcade](code/arcade.md)         | `src/retrospeedlab/arcade`     | What players get: the games site, the itch.io pack, preview and route tools        |
| [Search](code/search.md)         | `src/retrospeedlab/search`     | The TAS search, the PPO policy, the live relay and the lab                         |
| [Runner](code/runner.md)         | `src/retrospeedlab/runner`     | The rotation that searches every game in turn, the bandit split and the lab job    |
| [Backend](code/backend.md)       | `src/retrospeedlab/backend`    | FastAPI: runs, boards, replays, Discord, Twitch, promotion and alerts              |
| [Lake](code/lake.md)             | `src/retrospeedlab/lake`       | Kafka relay, Spark streaming, Delta tables, Airflow jobs and experiments           |
| [Maintainer](code/maintainer.md) | `deploy/maintainer`            | The automated developers that work the suite from Bugsink, the plans and Discord    |
| [Articles](code/articles.md)     | `src/retrospeedlab/articles`   | The weekly technical article and the open-source launch articles                   |
| [Web](code/web.md)               | `web/`                         | The website and the stream view                                                    |
| [Deploy](deploy.md)              | `deploy/`                      | One folder per app, the autodeploy, backups, the ops gate and the vault            |

## A record, step by step

1. The **runner** gives each game a turn on Kamado, the GPU server, and starts its **search**. Kamado is switched off and the search paused for now.
2. The search plays the **game** on headless **engine** consoles, level by level, and keeps the fastest segments.
3. After every segment the whole movie replays from power-on. Only a run that replays is a record.
4. The search relays the live run to the **backend** and publishes its events to **Kafka**.
5. The **site** and the **stream** read the backend; the stream view is what goes out on Twitch.
6. The **lake** turns the events into Delta tables, experiments and the bandit's worker shares for the next turn.
7. When something breaks, an alert becomes a **Bugsink** issue, and the **maintainer** picks it up; an outage goes to the owner's **Discord** channel at once.
