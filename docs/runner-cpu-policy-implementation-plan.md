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

## Test build, 2027-01-02

- The image is 3.5 GB instead of 11 GB. Trivy, high and critical: 0 and 0 (all severities: 5 medium, 4 low, as before).
- Smoke test without `--gpus` and without network: torch is `2.15.0+cpu` and sees no GPU, no NVIDIA, CUDA or Triton
  package is installed, the trainer's `policy_model` learns on `cpu` with one thread, and opencv, stable-baselines3,
  Kafka, OpenTelemetry, ffmpeg with libx264 and aac, git, gitleaks, node, claude, sudo to the agent, the runner CLI
  and the configured encoder all pass.
- The benchmark above in this image, CPU and one thread: 2.56 to 2.67 seconds per round under a load average of 23.
- The wheelhouse script, run on a symlinked copy of the data server's wheelhouse, fetched exactly one file,
  `torch-2.15.0+cpu`, from the PyTorch CPU index.

## Open

- After the merge and the autodeploy: compare live policy rounds with the 3.5 seconds above. The live runner app keeps
  its `--gpus all` docker option, which is harmless there; a new server gets none from the setup.
  Experiment: none, internal runner.
