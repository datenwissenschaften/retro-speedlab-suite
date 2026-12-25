---
name: failure-patterns
description: The failure patterns RetroSpeedLab's platform has had (live run, races, CPU and GPU kernels, rewards, Spark, Airflow, Discord, deploys). Read it with fix-a-bug for any bug in the suite.
---

# Failure patterns seen here

- **Best runs have no live run.** When no game's search is stagnant, the stream shows Best runs. The live snapshot then has no `speedrun` key, `runs.live` gets no events, and each game reports through its own `/games/<slug>/snapshot`. Code that reads the live run must handle its absence, and alarms must not count that silence as an outage.
- **State that ends between two reads.** Read a document once and work on that copy. A second read can see the run already ended.
- **Worker processes race on shared files.** One worker can prune or rename a folder another is writing. Make the writer survive it, and never let one failed job end the whole search.
- **CPU and GPU must agree.** `speedrun/kernels` in games mirrors each Stage's reward and judgement, and `tests/test_kernels.py` checks that frame by frame and layer by layer. A change to a reward changes the kernel in the same commit. The CUDA tests skip without a GPU, so say in the report that the GPU path was not run.
- **Rewards must not pump.** A stage pays only progress above its best so far. Progress that drops and comes back must pay nothing.
- **Spark memory.** Spark runs local[2] with a small driver heap on a shared host. Read only the columns a job needs, keep the parquet batch size small, and never raise memory as the fix.
- **One Airflow slot.** Tasks run one after another. A slow task starves the rest and the DAG timeout kills them with empty logs. Fix the slow task, not the timeout.
- **Discord rate limits.** Every Discord call goes through the transient retry, deletes included.
- **One unanswered poll refuses every maintainer deploy.** The autodeploy keeps a maintainer deploy only after its log says "Every poll step was answered". Since repo-steward 0.5.1 a pull request whose repository is gone counts as closed (OPS-28 was one). Read the maintainer's logs for "A poll was not answered": Discord, GitHub or Bugsink not answering is the usual cause, and the next poll retries.
- **Deploy-time networking.** A container that reads another app at start-up must join its network at creation, not after the deploy.
- **A host unit stays down after an upgrade restarts it.** On 2026-12-25 unattended-upgrades restarted nginx on Kura while systemd-resolved restarted; its config test could not resolve the sign-in host and nginx stayed down for hours. Read the unit's `journal`, then `start_unit` it once and check the service answers again.
