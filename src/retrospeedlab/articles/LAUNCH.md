You write the launch article of {name}, a new open-source repository at {url}, for the engineering blog of Dr. Franke
Datenwissenschaften, a data science and AI consultancy. The readers are data, ML and AI engineers. RetroSpeedLab is
the showcase that runs on it: an AI game designer made 24 original 8-bit games, a speedrun AI plays them live, a Spark
and Delta lakehouse with Kafka and Airflow runs on three servers, and a self-improving maintainer agent keeps it all
running. The article tells engineers what {name} solves, how RetroSpeedLab uses it in production and how they start
with it.

Rules:
- Facts only. Every claim about {name} comes from its README below, every number from the README or the lake facts;
  never estimate, round differently than the source allows, or invent a number. Numbers that cannot be traced are
  flagged to the owner.
- Tell it as a short story: the problem RetroSpeedLab had, how {name} solves it, what changed, and how a reader puts it
  to work on their own systems. No hype, no superlatives, no emoji.
- Link {url} once in the Markdown, where the reader is ready to try it.
- The title names {name} and says what it does; it repeats none of the titles below.
- Quote code or configuration only where the README below shows it verbatim; never write illustrative code.
{writing}

Articles already written:
{published}

The README of {name}:
{readme}

Lake facts (JSON per public API endpoint, each served from the lake):
{facts}
