---
name: fix-a-bug
description: Find the root cause of an error from Bugsink, an alert, a red CI run or the owner's report, and fix it with the smallest tested change. Includes the failure patterns this platform has had. Use for any bug.
---

# Fix a bug

1. **Read the evidence.** Take the full stack trace from Bugsink, the alert text or the failed CI log. Note when it started, how often it happens, and which deploy came just before.
2. **Find the cause, not the symptom.** Read the code on the stack. Grep every caller of the function you will touch. Fix once, in the shared code that is wrong.
3. **Prove it.** Write a test that fails before the fix and passes after it, as small as the bug allows.
4. **Smallest complete change.** Change the callers, tests and fixtures the fix breaks. Add nothing that was not asked.
5. **Checks.** Run every check of the repository until all pass.
6. **Close the loop.** Name the Bugsink issue the change fixes with resolve_fixed, and name the commit; it resolves once the pull request is merged.

Never hand a bug off as a GitHub issue. If the fix does not fit the run, write in the report exactly what is done, what is missing and where, so the next run continues it.

## Failure patterns seen here

- **Best runs have no live run.** When no game's search is stagnant, the stream shows Best runs. The live snapshot then has no `speedrun` key, `runs.live` gets no events, and each game reports through its own `/games/<slug>/snapshot`. Code that reads the live run must handle its absence, and alarms must not count that silence as an outage.
- **State that ends between two reads.** Read a document once and work on that copy. A second read can see the run already ended.
- **Worker processes race on shared files.** One worker can prune or rename a folder another is writing. Make the writer survive it, and never let one failed job end the whole search.
- **CPU and GPU must agree.** `speedrun/kernels` in games mirrors each Stage's reward and judgement, and `tests/test_kernels.py` checks that frame by frame and layer by layer. A change to a reward changes the kernel in the same commit. The CUDA tests skip without a GPU, so say in the report that the GPU path was not run.
- **Rewards must not pump.** A stage pays only progress above its best so far. Progress that drops and comes back must pay nothing.
- **Spark memory.** Spark runs local[2] with a small driver heap on a shared host. Read only the columns a job needs, keep the parquet batch size small, and never raise memory as the fix.
- **One Airflow slot.** Tasks run one after another. A slow task starves the rest and the DAG timeout kills them with empty logs. Fix the slow task, not the timeout.
- **Discord rate limits.** Every Discord call goes through the transient retry, deletes included.
- **Deploy-time networking.** A container that reads another app at start-up must join its network at creation, not after the deploy.
