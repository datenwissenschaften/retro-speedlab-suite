# PPO policy on the CPU: implementation plan

The policy trainer refuses to start without an NVIDIA GPU (`search/gpu.py`), so the runner needs one and its image
carries CUDA torch and the NVIDIA libraries. The policy is a small `MlpPolicy` (2048 RAM bytes in, two layers of 256),
which Stable-Baselines3 itself means to run on the CPU. Training it on the CPU lets the runner move to a server
without an NVIDIA GPU and drops the CUDA libraries from the image.

## Measured 2027-01-02

On the GPU server (6 cores, 12 threads) under the live rotation's load (load average about 14), in the runner image,
the trainer's own `policy_model` with two emulators that cost nothing, median of 5 to 8 rounds of 2048 decisions:

| Device | Torch threads | Wall seconds per round | CPU seconds per round |
|--------|---------------|------------------------|-----------------------|
| GPU    | 6             | 2.49 to 2.64           | 2.48 to 2.62          |
| CPU    | 6 (default)   | 5.10                   | 24.8                  |
| CPU    | 1             | 2.79 to 2.96           | 2.79 to 2.96          |
| CPU    | 2             | 2.58                   | 5.08                  |
| CPU    | 4             | 2.59                   | 9.55                  |

A live round on the GPU took about 3.5 seconds at the time, emulator steps included.

## Decisions

- The policy trains on the CPU with one torch thread: about 12 % slower than on the GPU for the policy's own work,
  about 8 % for a whole round, and almost no more CPU time. Torch's default of one thread per core competes with the
  emulators and doubles the round.
- Torch comes from the PyTorch CPU index on Linux, so the image carries no CUDA or NVIDIA library. The wheelhouse
  fetches that pin from the same index.
- The runner app no longer gets `--gpus all` from its setup; a server without an NVIDIA runtime could not start it.

## Acceptance

```gherkin
Feature: The policy trains on the CPU

  Scenario: No GPU in the machine
    Given a machine whose torch sees no GPU
    When the policy starts training
    Then it trains on the CPU with one torch thread

  Scenario: The runner image carries no CUDA
    Given the runner image built from the Dockerfile
    When its Python packages are listed
    Then torch is the CPU build and no NVIDIA package is installed
    And the runner's smoke test passes without a GPU attached
```

## Open

1. Test RED, change the trainer, GREEN; switch torch to the CPU index and relock.
2. Teach the wheelhouse the CPU index; drop `--gpus all` from the runner setup; update the docs.
3. Test build on the GPU server: smoke test without `--gpus`, Trivy, image size against today's.
4. After the owner's OK: push and open the PR; after the deploy, compare live policy rounds with the 3.5 seconds above.
   Experiment: none, internal runner.
