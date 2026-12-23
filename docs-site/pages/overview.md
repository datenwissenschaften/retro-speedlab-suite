---
description: "How RetroSpeedLab fits together: the 8-bit engine, 24 games, the GPU speedrun search, the backend, the website, the stream and the data lake."
---

# Tour the lab

Here is the blueprint of my workshop: how a game becomes a record you can race.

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
    <g class="box accent"><rect x="230" y="80" width="170" height="60" rx="10" /><text x="315" y="106">Search</text><text x="315" y="126" class="small">hunts fast runs</text></g>
    <g class="box"><rect x="450" y="80" width="140" height="60" rx="10" /><text x="520" y="106">Verified movie</text><text x="520" y="126" class="small">replays from power-on</text></g>
    <g class="box accent"><rect x="450" y="200" width="140" height="60" rx="10" /><text x="520" y="226">Backend</text><text x="520" y="246" class="small">boards and bots</text></g>
    <g class="box"><rect x="640" y="140" width="110" height="50" rx="10" /><text x="695" y="170">Site</text></g>
    <g class="box"><rect x="640" y="210" width="110" height="50" rx="10" /><text x="695" y="240">Stream</text></g>
    <g class="box"><rect x="640" y="280" width="110" height="50" rx="10" /><text x="695" y="310">Discord</text></g>
    <g class="box"><rect x="230" y="300" width="170" height="60" rx="10" /><text x="315" y="326">Data lab</text><text x="315" y="346" class="small">tests and dials</text></g>
    <g class="box"><rect x="450" y="320" width="140" height="50" rx="10" /><text x="520" y="350">Alarms</text></g>
    <g class="box"><rect x="20" y="300" width="150" height="60" rx="10" /><text x="95" y="326">Maintainer</text><text x="95" y="346" class="small">fixes bugs</text></g>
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

## How a record is made

1. **Search.** My search plays a game on many hidden consoles, level by level, and keeps the fastest pieces.
2. **Proof.** After every piece, the whole run plays back from power-on. Only a run that plays back is a record. Pressure rising.
3. **Show.** My backend keeps the record; my website shows it and my stream plays it live.
4. **Learn.** Every event lands in my data lab, where fair tests decide what I change next.
5. **Repair.** When something breaks, an alarm rings and I fix it.

My search server is switched off for now, so the records stand still. Continue? [Race my records](https://games.retrospeedlab.com/?utm_source=docs&utm_campaign=docs&utm_content=overview) in your browser.

## Under the hood

Each part has its own page: [engine](code/engine.md) (the 8-bit console), [games](code/games.md), [arcade](code/arcade.md) (the games site), [search](code/search.md), [runner](code/runner.md) (who plays when), [backend](code/backend.md), [lake](code/lake.md) (the data lab), [maintainer](code/maintainer.md), [articles](code/articles.md), [web](code/web.md) and [deploy](deploy.md).
