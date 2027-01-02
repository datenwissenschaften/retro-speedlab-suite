# Runner on Wolfi: implementation plan

The runner image sits on `python:3.12-slim` (Debian 13). Trivy finds 3 critical and 101 high findings in its Debian
packages, none with a fix: half come with the base (util-linux, krb5, sqlite, expat), the rest with ffmpeg and git.
Wolfi is a glibc distribution built for containers and patched continuously, so torch, CUDA and `--gpus all` keep
working where Alpine's musl would not.

## Decisions

- Base `cgr.dev/chainguard/wolfi-base`, pinned by digest. It and the Wolfi packages are open source and free; the
  versioned Chainguard images are paid, so the image installs `python-3.12` itself instead of using them.
- Packages are installed by name, like the `apt-get install` before, so a rebuild takes the current fixes.
- The GNU tools the agents' shell relies on (bash, coreutils, grep, sed, findutils, tar, gzip, diffutils, procps) are installed
  explicitly: Wolfi's base has only busybox.
- Node stays copied from the pinned Node image, so its version does not change with this step.

## Acceptance

```gherkin
Feature: The runner image on Wolfi

  Scenario: Fewer known vulnerabilities
    Given the runner image built from the Wolfi Dockerfile
    When Trivy scans it for high and critical findings
    Then it reports no critical finding
    And it reports fewer high findings than the Debian image

  Scenario: The runner still works
    Given the runner image built from the Wolfi Dockerfile
    When it starts with the GPU attached
    Then torch sees the GPU
    And opencv, ffmpeg, git, gitleaks, node and claude run
    And ffmpeg encodes with the configured video encoder
    And the runner user can run a command as the agent user through sudo
    And the agent user finds `kill`, so a lab run's leftover processes end
    And the runner's command line loads its config
```

## Test build, 2027-01-02

- Trivy, high and critical: Debian 3 critical, 101 high; Wolfi 0 and 0 (Wolfi detected, 146 packages; all severities:
  5 medium, 4 low).
- Smoke test, GPU attached and no network, same script on both images: torch on the GPU, opencv, stable-baselines3,
  Kafka, OpenTelemetry, ffmpeg with libx264 and aac, git, gitleaks, node, claude, sudo to the agent, the runner CLI and
  UTF-8 all pass on Wolfi.
- Found on the way: in the Debian image `sudo --user=agent -- kill` finds no `kill` (procps is missing), so the lab's
  `kill -KILL -1` after a run does nothing and nobody notices (`check=False`). Wolfi's image installs procps.

## Open

- **NVENC.** Wolfi's ffmpeg (7.1 up to 9.1) has no `h264_nvenc`, and the rotation stops at start because the runner's
  config asks for it (`require_encoder`). The owner decides:
  - switch the runner's config to `libx264`: nothing to maintain, Trivy sees ffmpeg; costs CPU beside the search
    (test: 5 minutes of 512x480 at 60 fps took 28 s and about 107 CPU seconds on the loaded GPU server), or
  - ship a prebuilt ffmpeg with NVENC through the wheelhouse, pinned by checksum like Claude Code: keeps the GPU
    encoder, but Trivy cannot see that binary, so its updates are ours.
- Then rebuild, run the smoke test again, and after the owner's OK merge, so the autodeploy ships it, and watch the
  first rotation. Experiment: none, internal image.
