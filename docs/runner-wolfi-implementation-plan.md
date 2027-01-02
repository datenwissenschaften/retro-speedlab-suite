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
    And the runner user can run a command as the agent user through sudo
    And the runner's command line loads its config
```

## Steps

1. Wolfi Dockerfile on branch `feat/runner-wolfi`. Experiment: none, internal image.
2. Test build on the GPU server from the wheelhouse, without deploying. Experiment: none, internal image.
3. Trivy scan and smoke test of old and new image side by side. Experiment: none, internal image.
4. After the owner's OK: merge, so the autodeploy ships it, and watch the first rotation. Experiment: none, internal
   image.
